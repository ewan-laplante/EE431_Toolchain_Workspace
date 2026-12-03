#!/usr/bin/env python3
"""Read-only source acceptance checks for the EE431 Sklansky adders.

All writable tool inputs, logs, and outputs are under the chosen verification
run directory. The baseline mode never accesses a finished layout.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
REFERENCES = PROJECT.parent
PDK = Path(os.environ.get("SKY130A_ROOT", Path(os.environ.get(
    "PDK_ROOT", "/usr/local/share/pdk")) / "sky130A"))
SOURCES = {
    4: REFERENCES / "Sklansky_4bit_Adder" / "workspace",
    8: REFERENCES / "Sklansky_8bit_Adder" / "workspace",
    16: REFERENCES / "Sklansky_16bit_Adder_Workspace" / "Sklansky_16bit_Adder" / "workspace",
}
GATES = {
    "and": "AndGate",
    "or": "OrGate",
    "xor": "XorGate",
    "nand": "NandGate",
    "nor": "NorGate",
    "inverter": "NotGate",
}
COUNTS = {4: (22, 16), 8: (54, 28), 16: (129, 51)}
MAGIC_LAYOUTS = {4: "Sklansky_4bit_Power_Routed", 8: "Sklansky_8bit_Combined",
                 16: "Sklansky_16bit_Combined"}


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def execute(command, cwd, log, timeout=600, input_text=None, extra_env=None):
    tool_state = cwd / ".tool-state"
    for name in ("cache", "config", "home", "tmp"):
        (tool_state / name).mkdir(parents=True, exist_ok=True)
    env = os.environ | {
        "HOME": str(tool_state / "home"),
        "TMPDIR": str(tool_state / "tmp"),
        "XDG_CACHE_HOME": str(tool_state / "cache"),
        "XDG_CONFIG_HOME": str(tool_state / "config"),
    } | (extra_env or {})
    with log.open("w") as output:
        try:
            result = subprocess.run(command, cwd=cwd, env=env, input=input_text,
                                    stdout=output, stderr=subprocess.STDOUT,
                                    text=True, timeout=timeout)
        except subprocess.TimeoutExpired as error:
            raise RuntimeError(f"{command[0]} exceeded {timeout} seconds, see {log}") from error
    require(result.returncode == 0, f"{command[0]} exited {result.returncode}, see {log}")
    return log.read_text()


def copy_sources(bits, run, *, relocate=True):
    source = SOURCES[bits]
    staged = run / "sch"
    staged.mkdir()
    provenance = {}
    pins = sorted((source / "sch").glob("*.sym"))
    schematics = sorted((source / "sch").glob("*_custom_SKY130.sch"))
    cells = [source / "sch" / f"{name}.sch" for name in ("AND", "OR", "XOR", "NAND", "NOR", "Inverter")]
    devices = sorted((source / "devices").glob("*.sym"))
    for file in pins + schematics + cells + devices:
        destination = (staged / "devices" / file.name) if file in devices else (staged / file.name)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, destination)
        provenance[str(destination.relative_to(staged))] = {
            "source": str(file), "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        }
    old_path = "/home/ee431/workspace/NAND/NAND.sym"
    xor = staged / "XOR.sch"
    text = xor.read_text()
    if relocate and old_path in text:
        xor.write_text(text.replace(old_path, "NAND.sym"))
        provenance["XOR.sch"]["path_relocation"] = {old_path: "NAND.sym"}
    write_json(run / "source-provenance.json", provenance)
    return staged


def make_reference(bits, run, staged):
    rc = run / "xschemrc"
    rc.write_text('set XSCHEM_LIBRARY_PATH "[pwd]:${XSCHEM_SHAREDIR}/xschem_library:$env(LF_QA_PDK_SYMBOLS)"\n'
                  'set USER_CONF_DIR $env(LF_QA_XSCHEM_CONFIG)\n')
    conf = run / "config"
    conf.mkdir()
    top = f"Sklansky_{bits}bit_custom_SKY130"
    netlist_name = "xschem.spice"
    log = run / "xschem.log"
    output = execute(
        ["xschem", "--rcfile", str(rc), "-x", "-q", "-n", "-s", "-o", str(run),
         "-N", netlist_name, f"{top}.sch"], staged, log,
        extra_env={
            "LF_QA_PDK_SYMBOLS": str(PDK / "libs.tech" / "xschem"),
            "LF_QA_XSCHEM_CONFIG": str(conf),
        },
    )
    require(not re.search(r"symbol.*missing|not found|undriven|open pin|error", output, re.I),
            f"Xschem produced a dependency or electrical diagnostic, see {log}")
    raw = (run / netlist_name).read_text()
    require(f"**.subckt {top} " in raw and "**.ends" in raw,
            "Missing Xschem top-level SPICE header or footer")
    # Xschem comments its direct top-level wrapper. Activate that wrapper so
    # a standalone testbench and LVS both use the same electrical definition.
    reference = run / "reference.spice"
    active = re.sub(r"(?m)^\*\*(\.subckt[^\n]*)(\n\*\+[^\n]*)*",
                    lambda match: match[0][2:].replace("\n*+", "\n+"), raw, count=1)
    reference.write_text(active.replace("**.ends", ".ends", 1))
    return top, reference


def spice_blocks(path):
    blocks = {}
    active = None
    merged = []
    for line in path.read_text().splitlines():
        if line.lstrip().startswith("+"):
            require(bool(merged), "Invalid SPICE continuation")
            merged[-1] += " " + line.lstrip()[1:].strip()
        else:
            merged.append(line.strip())
    for line in merged:
        fields = line.split()
        if not fields:
            continue
        if fields[0].lower() == ".subckt":
            active = fields[1].lower()
            require(active not in blocks, f"Duplicate SPICE definition {active}")
            blocks[active] = {"pins": fields[2:], "body": [], "name": fields[1]}
        elif fields[0].lower() == ".ends":
            require(active, "SPICE .ends outside a subcircuit")
            active = None
        elif active:
            blocks[active]["body"].append(fields)
    require(active is None, "Unterminated SPICE subcircuit")
    return blocks


def gate_records(blocks, top, *, flatten=True):
    source = blocks[top.lower()]
    rows = []

    def visit(definition, bindings, path):
        for fields in definition["body"]:
            first = fields[0]
            if first.startswith("*"):
                continue
            require(first.lower().startswith("x"), f"Unexpected device at {'/'.join(path)}: {fields}")
            name, *actuals, model = fields
            formal = blocks[model.lower()]["pins"]
            require(len(formal) == len(actuals), f"Invalid pin count for {name}/{model}")
            instance_path = path + [name]
            pins = {}
            for pin, net in zip(formal, actuals, strict=True):
                scoped = "/".join(path + [net])
                pins[pin] = bindings.get(net.casefold(), scoped)
            kind = GATES.get(model.lower())
            if kind:
                rows.append({"name": "/".join(instance_path), "subcircuit": model,
                             "kind": kind, "pins": pins})
            elif flatten:
                visit(blocks[model.lower()], {k.casefold(): v for k, v in pins.items()}, instance_path)
            else:
                raise RuntimeError(f"Unexpected logical hierarchy in extension fixture: {model}")

    visit(source, {net.casefold(): net for net in source["pins"]}, [])
    return rows


def reference_summary(bits, top, reference, run):
    blocks = spice_blocks(reference)
    top_block = blocks[top.lower()]
    ports = {row[1]: row[0][2:] for row in top_block["body"] if row[0] in
             {"*.ipin", "*.opin", "*.iopin"}}
    instances = gate_records(blocks, top)
    expected_gate_count, expected_port_count = COUNTS[bits]
    require(len(instances) == expected_gate_count, f"Incorrect {bits}-bit baseline gate count")
    require(len(top_block["pins"]) == len(ports) == expected_port_count,
            f"Incorrect {bits}-bit baseline port count")
    require(set(ports) == set(top_block["pins"]), "Xschem port comments and top SPICE pins differ")
    expected_inputs = {f"{side}{i}" for side in ("A", "B") for i in range(bits)}
    expected_outputs = {f"S{i}" for i in range(bits)} | (
        {"Cout"} if bits == 16 else {f"G{bits - 1}_0", f"P{bits - 1}_0"})
    require({p for p, direction in ports.items() if direction == "ipin"} == expected_inputs,
            "Incorrect named input ports")
    require({p for p, direction in ports.items() if direction == "opin"} == expected_outputs,
            "Incorrect named output ports")
    require({p for p, direction in ports.items() if direction == "iopin"} == {"VDD", "GND"},
            "Missing or incorrect supply ports")
    for instance in instances:
        require(instance["pins"]["VDD"] == "VDD" and instance["pins"]["GND"] == "GND",
                f"Incorrect power bindings at {instance['name']}")
    nets = {net for instance in instances for net in instance["pins"].values()}
    result = {"top": top, "instances": instances, "ports": ports,
              "port_count": len(ports), "gate_count": len(instances),
              "internal_net_count": len(nets - ports.keys()),
              "kind_counts": dict(Counter(row["kind"] for row in instances))}
    write_json(run / "reference-connectivity.json", result)
    return result


def quick_vectors(bits):
    if bits == 4:
        return [(a, b) for b in range(16) for a in range(16)]
    file = SOURCES[bits] / "docs" / "quick_test_vectors.csv"
    with file.open(newline="") as data:
        return [(int(row["A_decimal"]), int(row["B_decimal"])) for row in csv.DictReader(data)]


def quick_simulation(bits, top, reference, run):
    vectors = quick_vectors(bits)
    ports = spice_blocks(reference)[top.lower()]["pins"]
    period = 50
    outputs = [p for p in ports if p.startswith("S") or
               p.startswith(("G", "P")) and p != "GND" or p == "Cout"]
    inputs = [p for p in ports if p.startswith(("A", "B"))]
    model = PDK / "libs.tech" / "ngspice" / "sky130.lib.spice"
    lines = ["* Independent quick test using the original design", f'.lib "{model}" tt',
             ".temp 27", "Vpower VDD 0 1.8"]
    lines += [" ".join(("XUUT", *("0" if p == "GND" else p for p in ports), top))]
    lines += [line for line in reference.read_text().splitlines() if line.strip().lower() != ".end"]
    for port in inputs:
        side = 0 if port.startswith("A") else 1
        position = int(port[1:])
        value = lambda pair: 1.8 if pair[side] & (1 << position) else 0
        last = value(vectors[0])
        pairs = [f"0 {last}"]
        for i, pair in enumerate(vectors[1:], 1):
            current = value(pair)
            if current != last:
                pairs.append(f"{i * period}n {last} {i * period + 0.1}n {current}")
                last = current
        lines.extend([f"V{port} {port} 0 PWL(", *(f"+ {pair}" for pair in pairs), "+ )"])
    lines.extend([f".tran 0.5n {period * len(vectors)}n", ".control", "run",
                  "set wr_vecnames", "set wr_singlescale",
                  "wrdata transient.dat " + " ".join(f"v({p})" for p in outputs),
                  "quit", ".endc", ".end", ""])
    deck = run / "quick-testbench.spice"
    deck.write_text("\n".join(lines))
    log = run / "ngspice.log"
    execute(["ngspice", "-b", deck.name], run, log)
    waveform = run / "transient.dat"
    require(waveform.is_file(), f"ngspice did not produce a waveform, see {log}")
    return verify_waveform(bits, outputs, vectors, period, run)


def verify_waveform(bits, outputs, vectors, period, run):
    waveform = run / "transient.dat"
    lines = iter(waveform.read_text().splitlines())
    columns = next(lines).casefold().split()[1:]
    require(columns == [f"v({p.casefold()})" for p in outputs], f"Unexpected waveform columns {columns}")
    samples = iter(list(map(float, row.split())) for row in lines if row.strip())
    sample = next(samples)
    checks = []
    failures = []
    for i, (a, b) in enumerate(vectors):
        when = (i * period + 0.75 * period) * 1e-9
        while sample[0] < when:
            sample = next(samples)
        actual = {p: int(v > 0.9) for p, v in zip(outputs, sample[1:], strict=True)}
        expected = {
            p: ((a + b) >> int(p[1:])) & 1 if p.startswith("S") else
            int(a ^ b == (1 << bits) - 1) if p.startswith("P") else
            (a + b) >> bits for p in outputs
        }
        margins = min(abs(0.9 - v) for v in sample[1:])
        check = {"vector": i, "A": a, "B": b, "sample_seconds": sample[0],
                 "threshold_margin_volts": round(margins, 6), "expected": expected, "actual": actual}
        checks.append(check)
        if actual != expected or margins < 0.2:
            failures.append(check)
    summary = {"passed": not failures, "vectors": len(checks), "outputs": outputs,
               "period_ns": period, "voltage_threshold": 0.9,
               "minimum_threshold_margin_volts": min(x["threshold_margin_volts"] for x in checks),
               "failures": failures}
    write_json(run / "simulation-checks.json", checks)
    write_json(run / "simulation-summary.json", summary)
    require(not failures, f"{len(failures)} of {len(vectors)} quick simulation vectors failed")
    return summary


def independent_verify(layout, reference, ref_top, run):
    run.mkdir(parents=True)
    layout = layout.resolve()
    require(layout.suffix == ".mag" and re.fullmatch(r"[A-Za-z0-9_.-]+", layout.stem),
            f"Unsupported layout path {layout}")
    for file in layout.parent.glob("*.mag"):
        shutil.copyfile(file, run / file.name)
    tcl = f"""load {layout.stem}
select top cell
expand
drc style drc(full)
box values -10000um -10000um 10000um 10000um
drc check
drc catchup
puts "QA_FULL_DRC_COUNT: [drc list count total]"
extract all
ext2spice lvs
ext2spice -o layout.spice
puts "QA_EXTRACTION_COMPLETE"
quit -noprompt
"""
    (run / "verify.tcl").write_text(tcl)
    magic_log = run / "magic.log"
    magic = execute(["magic", "-dnull", "-noconsole", "-rcfile",
                     str(PDK / "libs.tech" / "magic" / "sky130A.magicrc")],
                    run, magic_log, input_text=tcl)
    drc = re.search(r"QA_FULL_DRC_COUNT:\s*(\d+)", magic)
    require(drc is not None, f"Magic did not report full-chip DRC, see {magic_log}")
    extracted = run / "layout.spice"
    require("QA_EXTRACTION_COMPLETE" in magic and extracted.is_file(),
            f"Magic did not deliver the extracted layout netlist, see {magic_log}")
    expected = spice_blocks(reference)[ref_top.lower()]["pins"]
    physical = spice_blocks(extracted)[layout.stem.casefold()]["pins"]
    ports_match = {p.casefold() for p in physical} == {p.casefold() for p in expected}
    netgen_log = run / "netgen.log"
    report = run / "lvs.txt"
    execute(["netgen", "-batch", "lvs", f"{extracted} {layout.stem}", f"{reference} {ref_top}",
             str(PDK / "libs.tech" / "netgen" / "sky130A_setup.tcl"), report.name], run, netgen_log)
    unique = report.is_file() and "Circuits match uniquely." in report.read_text()
    summary = {"drc": int(drc.group(1)), "extraction": True, "lvs_unique": unique,
               "ports_match": ports_match, "layout_sha256": hashlib.sha256(layout.read_bytes()).hexdigest()}
    write_json(run / "verification-summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bits", type=int, choices=COUNTS)
    parser.add_argument("run", type=Path, help="New evidence directory under LogicForgeStudio")
    parser.add_argument("--simulate", action="store_true")
    layouts = parser.add_mutually_exclusive_group()
    layouts.add_argument("--fresh-layout", type=Path)
    layouts.add_argument("--verify-existing-reference", action="store_true")
    args = parser.parse_args()
    run = args.run.resolve()
    require(run.is_relative_to(PROJECT), "Evidence path must stay inside LogicForgeStudio")
    run.mkdir(parents=True)
    staged = copy_sources(args.bits, run)
    top, reference = make_reference(args.bits, run, staged)
    connectivity = reference_summary(args.bits, top, reference, run)
    print(f"{top}: {connectivity['gate_count']} gates, {connectivity['port_count']} ports, "
          f"{connectivity['internal_net_count']} internal nets", flush=True)
    if args.simulate:
        print(f"Simulation: {quick_simulation(args.bits, top, reference, run)}", flush=True)
    if args.fresh_layout or args.verify_existing_reference:
        known = REFERENCES / "results" / f"{args.bits}bit" / "magic" / f"{MAGIC_LAYOUTS[args.bits]}.mag"
        layout = args.fresh_layout or known
        if args.fresh_layout:
            require(layout.resolve().is_relative_to(PROJECT), "Fresh layout must be inside LogicForgeStudio")
            require(layout.read_bytes() != known.read_bytes(), "Fresh layout matches the packaged baseline file")
        result = independent_verify(layout, reference, top, run / "independent-magic-netgen")
        print(f"{'Imported baseline' if args.verify_existing_reference else 'Fresh layout'}: {result}")
        require(result["drc"] == 0 and result["lvs_unique"] and result["ports_match"],
                "Physical acceptance failed, see independent verification evidence")


if __name__ == "__main__":
    main()
