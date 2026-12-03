#!/usr/bin/env python3
"""Compare known CircuitVerse exports against freshly netlisted Xschem gates."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
from pathlib import Path
import re
import sys

from acceptance import HERE, PROJECT, SOURCES, gate_records, require, spice_blocks, write_json

APP = PROJECT / "LogicForgeStudio"
sys.path.insert(0, str(APP))

CSV_FILES = {
    4: "gate_connections.csv",
    8: "circuitverse_gate_connections.csv",
    16: "circuitverse_gate_connections.csv",
}


def _key(value):
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def _named_rows(path):
    names = {
        "kind": ("gatetype", "gatekind"),
        "output": ("logicoutput", "outputnet", "xschemoutputnet"),
        "a": ("inputa", "input1"),
        "b": ("inputb", "input2"),
    }
    rows = {}
    with path.open(newline="") as source:
        for line in csv.DictReader(source):
            columns = {_key(name): value.strip() for name, value in line.items()}
            selected = {name: next(columns[k] for k in keys if k in columns) for name, keys in names.items()}
            output = selected["output"].casefold()
            require(output not in rows, f"Duplicate CSV gate output {output}")
            rows[output] = (selected["kind"], selected["a"].casefold(), selected["b"].casefold())
    return rows


def _graph_rows(graph):
    return {item.pins["Y"].casefold(): (item.kind, item.pins["A"].casefold(),
                                        item.pins.get("B", "").casefold()) for item in graph.instances}


def _source_rows(instances):
    return {row["pins"]["Y"].casefold(): (row["kind"], row["pins"]["A"].casefold(),
                                         row["pins"].get("B", "").casefold()) for row in instances}


def compare_named(schematic, csv_rows):
    shared = schematic.keys() & csv_rows.keys()
    mismatches = []
    swapped = []
    for output in sorted(shared):
        left, right = schematic[output], csv_rows[output]
        if left == right:
            continue
        if left[0] == right[0] and left[1:] == right[1:][::-1]:
            swapped.append(output)
        else:
            mismatches.append({"output": output, "xschem": left, "csv": right})
    return {"matches_named_gate_order": len(shared) - len(mismatches) - len(swapped),
            "commuted_inputs": swapped, "named_gates_only_in_xschem": sorted(schematic.keys() - shared),
            "named_gates_only_in_csv": sorted(csv_rows.keys() - shared), "direct_mismatches": mismatches}


def _topology(rows, inputs, outputs):
    def digest(*fields):
        return hashlib.sha256(" ".join(fields).encode()).hexdigest()

    signatures = {net.casefold(): digest("INPUT", port.casefold()) for port, net in inputs.items()}
    active = set()

    def topology(net):
        net = net.casefold()
        if net in signatures:
            return signatures[net]
        require(net not in active, f"Combinational cycle at {net}")
        require(net in rows, f"Undriven source topology at {net}")
        kind, a, b = rows[net]
        active.add(net)
        incoming = sorted(topology(source) for source in (a, b) if source)
        signatures[net] = digest(kind, *incoming)
        active.remove(net)
        return signatures[net]

    return Counter(topology(k) for k in rows), {p.casefold(): topology(n) for p, n in outputs.items()}


def compare_graphs(reference, expected, original):
    xschem_records, xschem_outputs = _topology(*reference)
    source_records, source_outputs = _topology(*original)
    return {
        "gate_counts": {"xschem": sum(xschem_records.values()), expected: sum(source_records.values())},
        "same_gate_topology": xschem_records == source_records,
        "unmatched_topologies": {"xschem": sum((xschem_records - source_records).values()),
                                 expected: sum((source_records - xschem_records).values())},
        "same_named_output_topology": xschem_outputs == source_outputs,
        "different_named_outputs": sorted(p for p in xschem_outputs.keys() | source_outputs.keys()
                                          if xschem_outputs.get(p) != source_outputs.get(p)),
    }


def check(bits):
    from logicforge.physical_circuit import load_csv

    run = HERE / f"baseline-{bits}bit"
    full_top = f"Sklansky_{bits}bit_custom_SKY130"
    compare_top = f"Sklansky_{bits}bit_extension_custom_SKY130" if bits > 4 else full_top
    blocks = spice_blocks(run / "reference.spice")
    ports = {row[1]: row[0][2:] for row in blocks[compare_top.casefold()]["body"]
             if row[0] in ("*.ipin", "*.opin", "*.iopin")}
    inputs = {net: net for net, direction in ports.items() if direction == "ipin"}
    outputs = {net: net for net, direction in ports.items() if direction == "opin"}
    xschem_rows = _source_rows(gate_records(blocks, compare_top, flatten=False))
    source = (SOURCES[bits] / "docs" / CSV_FILES[bits]).resolve()
    original = _named_rows(source)
    data = {"xschem_scope": compare_top, "original_csv": str(source), "counts": [len(xschem_rows), len(original)],
            **compare_named(xschem_rows, original)}
    port_selection = {"inputs": list(inputs), "outputs": list(outputs)}
    normalized = load_csv(source, ports=port_selection)
    data["csv_normalization"] = {
        "instances": len(normalized.instances), "power": normalized.power,
        "named_pin_rows_equal_to_original": _graph_rows(normalized) == original,
        **compare_graphs((xschem_rows, inputs, outputs), "normalized_csv",
                         (_graph_rows(normalized), inputs, outputs)),
    }
    legacy_files = tuple((APP / "examples" / "cv").glob(f"{bits}_bit_Sklansky*.cv"))
    require(len(legacy_files) == 1, "Missing legacy CircuitVerse upload")
    legacy = load_csv(legacy_files[0])
    data["legacy_cv"] = {
        "name": legacy_files[0].name,
        **compare_graphs((xschem_rows, inputs, outputs), "legacy_cv", (
            _graph_rows(legacy),
            {p.name: p.net for p in legacy.ports if p.direction == "input"},
            {p.name: p.net for p in legacy.ports if p.direction == "output"},
        )),
    }
    write_json(run / "circuitverse-comparison.json", data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bits", type=int, nargs="*")
    for width in parser.parse_args().bits or CSV_FILES:
        if width not in CSV_FILES:
            parser.error("bit width must be 4, 8, or 16")
        report = check(width)
        print(f"{width}-bit {report['counts']}: CSV {report['csv_normalization']}, legacy .cv {report['legacy_cv']}")
