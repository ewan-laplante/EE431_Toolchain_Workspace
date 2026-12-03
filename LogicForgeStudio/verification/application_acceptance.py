#!/usr/bin/env python3
"""Exercise LogicForge Studio with original full schematics and custom Magic masters."""
from __future__ import annotations

import argparse
import base64
from collections import defaultdict
import csv
import json
from pathlib import Path
import shutil
import sys

from acceptance import (
    HERE, PROJECT, PDK, REFERENCES, COUNTS, MAGIC_LAYOUTS, copy_sources, execute,
    independent_verify, quick_vectors, require, write_json,
)

APP = PROJECT / "LogicForgeStudio"
sys.path.insert(0, str(APP))

CELL_NAMES = ("AND", "OR", "XOR", "NAND", "NOR", "inverter")
DIRECTIONS = {"ipin": "input", "opin": "output", "iopin": "bidirectional"}


def _port_direction(name, direction):
    if direction == "bidirectional" and name in ("VDD", "GND"):
        return "power" if name == "VDD" else "ground"
    return direction


def _pin_equivalence(instances, ports):
    nets = defaultdict(set)
    for instance in instances:
        for pin, net in instance["pins"].items():
            nets[net.casefold()].add((instance["name"].casefold(), pin.casefold()))
    for port in ports:
        nets[port["net"].casefold()].add(("PORT", port["name"].casefold()))
    return {frozenset(group) for group in nets.values()}


def check_connectivity(bits, graph, output):
    truth = json.loads((HERE / f"baseline-{bits}bit" / "reference-connectivity.json").read_text())
    expected_ports = [{"name": name, "net": name, "direction": _port_direction(name, DIRECTIONS[direction])}
                      for name, direction in truth["ports"].items()]
    named_port_directions = {p["name"]: p["direction"] for p in graph["ports"]}
    require(named_port_directions == {p["name"]: p["direction"] for p in expected_ports},
            f"App's external port mapping differs for {bits}-bit")
    expected_models = {i["name"].casefold(): i["subcircuit"].casefold() for i in truth["instances"]}
    app_models = {i["name"].casefold(): i["subcircuit"].casefold() for i in graph["instances"]}
    require(app_models == expected_models, f"App's hierarchical gate instances differ for {bits}-bit")
    direct = _pin_equivalence(truth["instances"], expected_ports)
    app = _pin_equivalence(graph["instances"], graph["ports"])
    require(app == direct, f"App's electrical pin-to-net partition differs for {bits}-bit")
    require(graph["power"] == {"power": "VDD", "ground": "GND"}, "Supplies differ")
    require(len(graph["internal_nets"]) == truth["internal_net_count"], "Internal net count differs")
    for instance in graph["instances"]:
        require(instance["cell"].casefold() == instance["subcircuit"].casefold(),
                f"Unexpected master mapping for {instance['name']}")
        require(all(p.casefold() == q.casefold() for p, q in instance["physical_pins"].items()),
                f"Unexpected pin mapping for {instance['name']}")
    summary = {
        "status": "PASS", "bits": bits, "original_schematic": truth["top"],
        "gate_count": len(graph["instances"]), "port_count": len(graph["ports"]),
        "internal_net_count": len(graph["internal_nets"]),
        "pin_bindings": sum(len(i["pins"]) for i in graph["instances"]),
        "equivalent_electrical_nets": len(app), "power": graph["power"],
        "exact_hierarchical_instance_names": True, "external_ports_match": True,
        "all_pin_net_partitions_match": True, "physical_mappings": graph["mappings"],
    }
    write_json(output, summary)
    return summary


def write_vectors(bits, directory):
    truth = json.loads((HERE / f"baseline-{bits}bit" / "reference-connectivity.json").read_text())
    inputs = [name for name, direction in truth["ports"].items() if direction == "ipin"]
    outputs = [name for name, direction in truth["ports"].items() if direction == "opin"]
    directory.mkdir(exist_ok=True)
    with (directory / "vectors.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["A_decimal", "B_decimal", *inputs, *outputs])
        writer.writeheader()
        for a, b in quick_vectors(bits):
            row = {"A_decimal": a, "B_decimal": b}
            for name in inputs:
                word = a if name.startswith("A") else b
                row[name] = word >> int(name[1:]) & 1
            for name in outputs:
                if name.startswith("S"):
                    row[name] = (a + b) >> int(name[1:]) & 1
                elif name.startswith("P"):
                    row[name] = int(a ^ b == (1 << bits) - 1)
                else:
                    row[name] = (a + b) >> bits
            writer.writerow(row)
    return directory / "vectors.csv"


def independently_check_connections(workspace, independent, graph):
    layout_top = "logicforge_layout"
    ext = independent / f"{layout_top}.ext"
    equivs = defaultdict(set)
    for line in ext.read_text().splitlines():
        parts = line.split('"')
        if line.startswith(("merge ", "equiv ")) and len(parts) >= 5:
            left, right = parts[1].casefold(), parts[3].casefold()
            if left.rsplit("/", 1)[-1] == "vsubs" or right.rsplit("/", 1)[-1] == "vsubs":
                continue
            equivs[left].add(right)
            equivs[right].add(left)
    groups = {}
    for seed in equivs:
        if seed in groups:
            continue
        stack = [seed]
        while stack:
            node = stack.pop()
            if node not in groups:
                groups[node] = seed
                stack.extend(equivs[node])

    with (workspace / "magic" / "placement.csv").open(newline="") as stream:
        placed = {row["logical_instance"]: row["magic_instance"] for row in csv.DictReader(stream)}
    expected = defaultdict(set)
    for instance in graph["instances"]:
        cell = placed[instance["name"]]
        for formal, primary in instance["physical_pins"].items():
            for pin in (primary, *instance.get("physical_ties", {}).get(formal, ())):
                expected[instance["pins"][formal]].add(f"{cell}/{pin}".casefold())
    for port in graph["ports"]:
        expected[port["net"]].add(port["name"].casefold())
    by_component = {}
    for net, terminals in expected.items():
        connected = {groups.get(pin, pin) for pin in terminals}
        require(len(connected) == 1, f"Independent extraction found open {net}: {sorted(terminals)}")
        component = connected.pop()
        require(component not in by_component, f"Independent extraction found short {net}–{by_component.get(component)}")
        by_component[component] = net
    report = {
        "status": "PASS", "nets": len(expected), "signal_and_supply_terminals": sum(map(len, expected.values())),
        "power_and_ground_terminals": {role: len(expected[net]) - 1 for role, net in graph["power"].items()},
        "external_ports": len(graph["ports"]),
    }
    write_json(independent / "independent-connectivity.json", report)
    return report


def prepare_inputs(bits, run):
    raw = copy_sources(bits, run, relocate=False)
    magic = run / "masters"
    magic.mkdir()
    for name in CELL_NAMES:
        file = REFERENCES / "results" / f"{bits}bit" / "magic" / f"{name}.mag"
        shutil.copy2(file, magic / file.name)
    return raw, magic


def upload(file, *, name=None):
    return {"name": name or file.name, "data": base64.b64encode(file.read_bytes()).decode("ascii")}


def request_for(bits, raw, masters, vectors):
    schematic = raw / f"Sklansky_{bits}bit_custom_SKY130.sch"
    return {"name": f"Fresh_{bits}bit_Xschem", "source": "xschem", "process": "sky130A",
            "schematic": upload(schematic),
            "dependencies": [upload(p, name=p.relative_to(raw).as_posix()) for p in sorted(raw.rglob("*"))
                             if p.is_file() and p != schematic],
            "cell_source": "custom", "cells": [upload(p) for p in sorted(masters.iterdir())],
            "mapping": {}, "vectors": upload(vectors), "simulation": {"period_ns": 50}}


def main():
    from logicforge.eda_workspace import prepare_workspace

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bits", type=int, choices=COUNTS)
    parser.add_argument("run", type=Path)
    parser.add_argument("--route", action="store_true")
    parser.add_argument("--simulate", action="store_true")
    parser.add_argument("--reuse", action="store_true", help="Continue from an existing prepared workspace")
    args = parser.parse_args()
    run = args.run.resolve()
    require(run.is_relative_to(PROJECT), "Evidence must stay inside LogicForgeStudio")
    if args.reuse:
        prepared = json.loads((run / "workspace-result.json").read_text())
    else:
        run.mkdir(parents=True)
        raw, masters = prepare_inputs(args.bits, run)
        vectors = write_vectors(args.bits, run / "inputs")
        request = request_for(args.bits, raw, masters, vectors)
        preview = prepare_workspace(request, output_root=run, preview=True)
        write_json(run / "app-preview.json", preview)
        require(preview["summary"]["ready"], f"Preview failed: {preview}")
        prepared = prepare_workspace(request, output_root=run)
        write_json(run / "workspace-result.json", prepared)
    workspace = Path(prepared["workspace"])
    graph = json.loads((workspace / "connectivity.json").read_text())
    summary = check_connectivity(args.bits, graph, run / "connectivity-comparison.json")
    print(f"{args.bits}-bit application Xschem connectivity: {summary['pin_bindings']} exact pin bindings", flush=True)
    require(prepared["summary"]["simulation_ready"], "Workspace does not have a ready simulation")
    env = {"PYTHONPATH": str(APP), "PYTHONDONTWRITEBYTECODE": "1", "LOGICFORGE_APP_DIR": str(APP)}
    if args.route:
        execute(["bash", str(workspace / "scripts" / "run_eda.sh"), "--stage", "route"], workspace,
                run / "application-route.log", extra_env=env)
        execute(["bash", str(workspace / "scripts" / "run_eda.sh"), "--stage", "verify"], workspace,
                run / "application-verify.log", extra_env=env)
        independent = run / "independent-final"
        top = summary["original_schematic"]
        reference = HERE / f"baseline-{args.bits}bit" / "reference.spice"
        layout = workspace / "magic" / "logicforge_layout.mag"
        known = REFERENCES / "results" / f"{args.bits}bit" / "magic" / f"{MAGIC_LAYOUTS[args.bits]}.mag"
        require(layout.read_bytes() != known.read_bytes(), "Generated layout reused a packaged layout")
        verification = independent_verify(layout, reference, top, independent)
        require(verification["drc"] == 0 and verification["lvs_unique"] and verification["ports_match"],
                "Fresh application layout failed independent physical acceptance")
        print(f"{args.bits}-bit independent verification: {verification}", flush=True)
        print(f"{args.bits}-bit independent extracted connectivity: "
              f"{independently_check_connections(workspace, independent, graph)}", flush=True)
    if args.simulate:
        execute(["bash", str(workspace / "scripts" / "run_eda.sh"), "--stage", "simulate"], workspace,
                run / "application-simulation.log", extra_env=env)
        result = json.loads((workspace / "simulation" / "verification.json").read_text())
        require(result["status"] == "PASS" and result["oracle"] == "uploaded_vectors",
                "The generated application simulation did not pass independent functional vectors")
        print(f"{args.bits}-bit application simulation: {result['vector_count']} verified vectors", flush=True)


if __name__ == "__main__":
    main()
