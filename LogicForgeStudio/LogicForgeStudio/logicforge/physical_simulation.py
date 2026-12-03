"""Generate and verify a transient testbench for a physical-design workspace."""

from __future__ import annotations

import csv
import itertools
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import subprocess

from .circuit import CircuitError, KINDS
from .connectivity import circuit_identifier, spice_subcircuits


MAX_VECTORS = 1024
SETTINGS = {
    "period_ns": 100.0,
    "sample_fraction": 0.75,
    "vdd": 1.8,
    "temperature_c": 27.0,
    "corner": "tt",
}
SUPPORTED_DIRECTIVES = {".param", ".parameters", ".model", ".func"}
SUPPORTED_DEVICES = frozenset("bdgijlmqrvx")


def _settings(path: Path) -> dict:
    result = dict(SETTINGS)
    if path.is_file():
        try:
            overrides = json.loads(path.read_text())
        except (OSError, ValueError) as exc:
            raise CircuitError(f"Invalid simulation/settings.json: {exc}") from exc
        if not isinstance(overrides, dict) or set(overrides) - SETTINGS.keys():
            raise CircuitError("Simulation settings accept period_ns, sample_fraction, vdd, temperature_c, and corner")
        result.update(overrides)
    for name, lower, upper in (("period_ns", 1, 1000), ("sample_fraction", 0.2, 0.95),
                               ("vdd", 0.7, 1.95), ("temperature_c", -55, 125)):
        value = result[name]
        if type(value) not in (int, float) or not lower <= value <= upper:
            raise CircuitError(f"Simulation {name} must be between {lower} and {upper}")
    if result["corner"] not in ("tt", "ss", "ff", "sf", "fs"):
        raise CircuitError("Simulation corner must be tt, ss, ff, sf or fs")
    return result


def _reference(path: Path, name: str):
    if not path.is_file():
        raise CircuitError("Simulation needs netlists/reference.spice. Generate a compatible reference first.")
    blocks = spice_subcircuits(path.read_text())
    top = blocks.get(name.casefold())
    if top is None:
        raise CircuitError(f"Simulation reference has no subcircuit named {name}")
    lines = []
    for block in blocks.values():
        parameters = ("params:", *block.parameters) if block.parameters else ()
        lines.append(" ".join((".subckt", block.name, *block.pins, *parameters)))
        for statement in block.lines:
            if statement.startswith("*"):
                continue
            first = statement.split(maxsplit=1)[0].casefold()
            if first.startswith("."):
                allowed = first in SUPPORTED_DIRECTIVES
            else:
                allowed = first[0] in SUPPORTED_DEVICES and re.fullmatch(r"[a-z0-9_.$/@!+-]+", first)
            if not allowed:
                raise CircuitError(f"Unsupported simulation statement in {block.name}: {first}")
            lines.append(statement)
        lines.append(f".ends {block.name}")
    return top.pins, lines


def _ports(graph: dict, formal: tuple[str, ...]):
    graph_ports = {p["name"].casefold(): p for p in graph["ports"]}
    if set(graph_ports) != {pin.casefold() for pin in formal}:
        raise CircuitError("Schematic SPICE ports differ from the connectivity preview")
    inputs = tuple(p["name"] for p in graph["ports"] if p["direction"] == "input")
    outputs = tuple(p["name"] for p in graph["ports"] if p["direction"] == "output")
    if not inputs or not outputs:
        raise CircuitError("Digital simulation requires at least one input and one output")
    power = graph.get("power", {})
    if set(power) != {"power", "ground"} or power["power"] == power["ground"]:
        raise CircuitError("Simulation requires distinct power and ground nets")
    aliases = {}
    bindings = []
    for index, pin in enumerate(formal):
        port = graph_ports[pin.casefold()]
        net = port["net"]
        direction = port["direction"]
        if net == power["ground"]:
            node = "0"
        elif net == power["power"]:
            node = "lf_vdd"
        elif direction in ("input", "output"):
            node = f"lf_port_{index}"
        else:
            raise CircuitError(f"Simulation needs an input or output direction on port {pin}")
        aliases[port["name"]] = node
        bindings.append(node)
    if "0" not in bindings or "lf_vdd" not in bindings:
        raise CircuitError("Simulation requires top-level ports for both power nets")
    return inputs, outputs, aliases, bindings


def _read_vectors(path: Path, pins: tuple[str, ...]) -> list[dict[str, int]]:
    rows = []
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            records = csv.DictReader(stream, strict=True)
            headers = [field.strip().casefold() for field in records.fieldnames or ()]
            if len(set(headers)) != len(headers):
                raise CircuitError("Simulation vector CSV has duplicate column names")
            missing = [pin for pin in pins if pin.casefold() not in headers]
            if missing:
                raise CircuitError(f"Simulation vector CSV needs input and expected output columns: {', '.join(missing)}")
            records.fieldnames = headers
            for row in records:
                if len(rows) >= MAX_VECTORS:
                    raise CircuitError(f"Quick simulation accepts at most {MAX_VECTORS} vectors")
                if None in row:
                    raise CircuitError(f"Simulation vector CSV has too many fields on row {records.line_num}")
                values = {pin: (row[pin.casefold()] or "").strip() for pin in pins}
                invalid = [pin for pin, value in values.items() if value not in ("0", "1")]
                if invalid:
                    raise CircuitError(f"Simulation row {records.line_num} needs 0 or 1 for {', '.join(invalid)}")
                rows.append({pin: int(value) for pin, value in values.items()})
    except (OSError, UnicodeError, csv.Error) as exc:
        raise CircuitError(f"Cannot read simulation vector CSV: {exc}") from exc
    if not rows:
        raise CircuitError("Simulation vector CSV needs at least one data row")
    return rows


def _gate_order(graph: dict, inputs: tuple[str, ...], outputs: tuple[str, ...]):
    nets = {port["name"]: port["net"] for port in graph["ports"]}
    known = {nets[pin] for pin in inputs} | set(graph["power"].values())
    pending = []
    for instance in graph["instances"]:
        kind = instance.get("kind")
        roles = instance.get("physical_roles", {})
        pins = instance["pins"]
        pin_roles = {pin: roles.get(pin) for pin in pins}
        sources = tuple(net for pin, net in pins.items() if pin_roles[pin] == "input")
        destinations = tuple(net for pin, net in pins.items() if pin_roles[pin] == "output")
        arity = 1 if kind in ("NotGate", "Buffer") else 2
        if kind not in KINDS or len(sources) != arity or len(destinations) != 1:
            raise CircuitError(f"Provide simulation vectors with expected outputs for cell {instance['subcircuit']}")
        pending.append((KINDS[kind][1], sources, destinations[0]))
    ordered = []
    while pending:
        waiting = []
        for item in pending:
            _, sources, destination = item
            if all(source in known for source in sources):
                known.add(destination)
                ordered.append(item)
            else:
                waiting.append(item)
        if len(waiting) == len(pending):
            raise CircuitError("Cannot generate Boolean vectors for a cyclic or undriven circuit. Supply a vector CSV.")
        pending = waiting
    if any(nets[pin] not in known for pin in outputs):
        raise CircuitError("Cannot calculate a Boolean expectation for all output ports")
    return nets, ordered


def _generate_vectors(graph: dict, inputs: tuple[str, ...], outputs: tuple[str, ...]):
    nets, gates = _gate_order(graph, inputs, outputs)
    width = len(inputs)
    if width <= 5:
        input_rows = itertools.product((0, 1), repeat=width)
    else:
        rng = random.Random(431)
        input_rows = [(0,) * width, (1,) * width,
                      tuple(i % 2 for i in range(width)), tuple((i + 1) % 2 for i in range(width))]
        input_rows += [tuple(rng.randrange(2) for _ in inputs) for _ in range(28)]
    rows = []
    for values in dict.fromkeys(input_rows):
        row = dict(zip(inputs, values, strict=True))
        states = {nets[pin]: value for pin, value in row.items()}
        states.update({graph["power"]["power"]: 1, graph["power"]["ground"]: 0})
        for evaluate, sources, destination in gates:
            states[destination] = evaluate([states[source] for source in sources])
        row.update({pin: states[nets[pin]] for pin in outputs})
        rows.append(row)
    return rows


def _voltage_sources(inputs: tuple[str, ...], aliases: dict, rows: list[dict[str, int]], settings: dict):
    period = settings["period_ns"]
    rise = min(1.0, period / 20)
    voltage = settings["vdd"]
    lines = []
    for index, pin in enumerate(inputs):
        last = rows[0][pin] * voltage
        lines.extend([f"Vlf{index} {aliases[pin]} 0 PWL(", f"+ 0 {last:g}"])
        for number, row in enumerate(rows[1:], 1):
            current = row[pin] * voltage
            if current != last:
                timestamp = number * period
                lines.append(f"+ {timestamp:g}n {last:g} {timestamp + rise:g}n {current:g}")
                last = current
        lines.append("+ )")
    return lines


def prepare_simulation(workspace: Path, graph: dict, process_dir: Path) -> dict:
    """Write a reproducible testbench and the binary expectations it uses."""
    directory = workspace / "simulation"
    directory.mkdir(exist_ok=True)
    settings = _settings(directory / "settings.json")
    model = process_dir / "libs.tech" / "ngspice" / "sky130.lib.spice"
    if not model.is_file():
        raise CircuitError(f"SKY130 ngspice models missing at {model}")
    model_text = model.resolve().as_posix()
    if any(c in model_text for c in '\n\r"'):
        raise CircuitError("Installed model path contains unsupported characters")
    name = circuit_identifier(graph["name"], "simulation subcircuit")
    formal, reference = _reference(workspace / "netlists" / "reference.spice", name)
    inputs, outputs, aliases, bindings = _ports(graph, formal)
    vectors = directory / "vectors.csv"
    expected = directory / "expected.csv"
    pins = inputs + outputs
    if vectors.is_file():
        rows = _read_vectors(vectors, pins)
        oracle = "uploaded_vectors"
    else:
        rows = _generate_vectors(graph, inputs, outputs)
        oracle = "normalized_gate_connectivity"
    with expected.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=pins)
        writer.writeheader()
        writer.writerows(rows)
    period = settings["period_ns"]
    deck = directory / "quick.spice"
    deck.write_text("\n".join([
        "* LogicForge Studio transient testbench",
        f'.lib "{model_text}" {settings["corner"]}', f'.temp {settings["temperature_c"]:g}',
        f'VlfVdd lf_vdd 0 {settings["vdd"]:g}',
        " ".join(("XLF", *bindings, name)), *reference,
        *_voltage_sources(inputs, aliases, rows, settings),
        f".tran {period / 50:g}n {period * len(rows):g}n", ".control", "run",
        "set wr_vecnames", "set wr_singlescale",
        "wrdata transient.dat " + " ".join(f"v({aliases[pin]})" for pin in outputs),
        "quit", ".endc", ".end", "",
    ]))
    return {"status": "PREPARED", "testbench": "simulation/quick.spice",
            "expected": "simulation/expected.csv", "oracle": oracle, "vector_count": len(rows),
            "inputs": list(inputs), "outputs": list(outputs), "output_nodes": [aliases[p] for p in outputs],
            "settings": settings}


def _check_waveform(path: Path, prepared: dict, vectors: list[dict[str, int]]) -> tuple[float, list[dict]]:
    settings = prepared["settings"]
    period = settings["period_ns"]
    threshold = settings["vdd"] / 2
    margin_limit = settings["vdd"] / 9
    outputs = prepared["outputs"]
    failures = []
    minimum_margin = math.inf
    try:
        with path.open() as stream:
            header = next(stream).casefold().split()
            if header != ["time", *(f"v({n})" for n in prepared["output_nodes"])]:
                raise CircuitError("ngspice waveform has unexpected output columns")
            sample = [float(value) for value in next(stream).split()]
            for index, row in enumerate(vectors):
                target = (index + settings["sample_fraction"]) * period * 1e-9
                while sample[0] < target:
                    sample = [float(value) for value in next(stream).split()]
                if len(sample) != len(outputs) + 1 or not all(map(math.isfinite, sample)):
                    raise CircuitError("ngspice waveform includes malformed samples")
                margin = min(abs(value - threshold) for value in sample[1:])
                minimum_margin = min(minimum_margin, margin)
                for pin, value in zip(outputs, sample[1:], strict=True):
                    actual = int(value >= threshold)
                    if actual != row[pin] or abs(value - threshold) < margin_limit:
                        failures.append({"vector": index + 1, "port": pin, "expected": row[pin],
                                         "observed": actual, "volts": value})
    except (StopIteration, ValueError, IndexError, OSError) as exc:
        if isinstance(exc, CircuitError):
            raise
        raise CircuitError("ngspice waveform is incomplete or invalid") from exc
    return minimum_margin, failures


def run_simulation(workspace: Path, graph: dict, process_dir: Path) -> dict:
    """Run ngspice and fail if any requested output disagrees or is unstable."""
    directory = workspace / "simulation"
    directory.mkdir(exist_ok=True)
    log = directory / "ngspice.log"
    waveform = directory / "transient.dat"
    verification = directory / "verification.json"
    for artifact in (log, waveform, verification):
        artifact.unlink(missing_ok=True)
    result = {}
    try:
        result = prepare_simulation(workspace, graph, process_dir)
        exe = shutil.which("ngspice")
        if exe is None:
            raise CircuitError("ngspice is unavailable on PATH")
        tmp = directory / ".tmp"
        tmp.mkdir(exist_ok=True)
        env = os.environ | {"TMPDIR": str(tmp), "HOME": str(tmp)}
        with log.open("w") as output:
            try:
                proc = subprocess.run([exe, "-n", "-b", "quick.spice"], cwd=directory, env=env,
                                      stdout=output, stderr=subprocess.STDOUT, timeout=600, check=False)
            except subprocess.TimeoutExpired as exc:
                raise CircuitError("ngspice timed out. See simulation/ngspice.log.") from exc
            except OSError as exc:
                raise CircuitError(f"Could not run ngspice: {exc}") from exc
        if proc.returncode or not waveform.is_file():
            raise CircuitError("ngspice failed to produce a waveform. See simulation/ngspice.log.")
        vectors = _read_vectors(directory / "expected.csv", tuple(result["inputs"] + result["outputs"]))
        margin, failures = _check_waveform(waveform, result, vectors)
        result.update({"failures": failures, "minimum_threshold_margin_volts": margin,
                       "waveform": "simulation/transient.dat", "log": "simulation/ngspice.log"})
        if failures:
            raise CircuitError(f"Simulation failed {len(failures)} output checks. See simulation/verification.json.")
    except CircuitError as exc:
        result.update({"status": "FAIL", "error": str(exc)})
        verification.write_text(json.dumps(result, indent=2) + "\n")
        raise
    result["status"] = "PASS"
    verification.write_text(json.dumps(result, indent=2) + "\n")
    return result
