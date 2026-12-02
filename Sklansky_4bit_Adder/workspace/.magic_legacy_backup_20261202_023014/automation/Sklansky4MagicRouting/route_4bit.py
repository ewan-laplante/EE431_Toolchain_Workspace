#!/usr/bin/env python3
"""Prepare and optionally run Magic's netlist-driven router for the 4-bit adder.

This is an initial signal-routing experiment, not a fully routed, LVS-clean chip.
The tool never writes to the user's original placed layout or source cells.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

TOP = 'Sklansky_4bit_Placed'
NET_NAME = 'Sklansky_4bit_Signal_Routes'
CANDIDATE = 'Sklansky_4bit_Routing_Candidate'
EXPECTED_GATES = 22
CELL_KINDS = ('AND', 'OR', 'XOR', 'NAND', 'NOR', 'inverter')
BUNDLED_CONNECTIONS = Path(__file__).resolve().parent / 'reference' / 'gate_connections.csv'
SIGNAL_PINS = ('A', 'B', 'Y')
SUPPLY_PINS = ('VDD', 'GND')


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline='') as fh:
        return list(csv.DictReader(fh))


def labels_from_magic(path: Path) -> list[dict[str, str]]:
    """Read top-level label records, not labels hidden inside used child cells."""
    found = []
    for lineno, line in enumerate(path.read_text().splitlines(), 1):
        parts = line.split()
        if not parts or parts[0] not in {'rlabel', 'flabel'}:
            continue
        # Magic rlabel: rlabel layer x1 y1 x2 y2 pos name...
        # Magic flabel: flabel layer x1 y1 x2 y2 pos font size rotate offset name...
        if parts[0] == 'rlabel' and len(parts) >= 8:
            name = ' '.join(parts[7:])
        elif parts[0] == 'flabel' and len(parts) >= 8:
            # Font labels are uncommon for electrical cell ports. Only take the
            # final token (and ask the user to review the audit if ambiguous).
            name = parts[-1]
        else:
            continue
        found.append({'name': name, 'layer': parts[1], 'line': str(lineno), 'record': line})
    return found


def pin_aliases(cells: dict[str, Path], file: Path | None) -> dict[str, dict[str, str]]:
    overrides = {}
    if file:
        overrides = json.loads(file.read_text())
        if not isinstance(overrides, dict):
            raise ValueError('--pin-map must be a JSON object keyed by cell')
    chosen = {}
    for cell in ('AND', 'OR', 'XOR'):
        labels = labels_from_magic(cells[cell])
        names = {l['name'] for l in labels}
        chosen[cell] = {}
        for role in SIGNAL_PINS + SUPPLY_PINS:
            specified = overrides.get(cell, {}).get(role)
            if specified:
                chosen[cell][role] = str(specified)
            else:
                matched = [s for s in names if s.lower() == role.lower()]
                chosen[cell][role] = matched[0] if len(matched) == 1 else ''
    return chosen


def validate_pin_map(cells: dict[str, Path], aliases: dict[str, dict[str, str]]) -> list[str]:
    problems = []
    for cell in ('AND', 'OR', 'XOR'):
        labels = labels_from_magic(cells[cell])
        names = {label['name'] for label in labels}
        for role in SIGNAL_PINS:
            actual = aliases[cell][role]
            if not actual:
                problems.append(f'{cell}: no top-level label matching {role}; found {sorted(names)}')
            elif actual not in names:
                problems.append(f'{cell}: mapped {role} to {actual!r}, but no such top-level Magic label; found {sorted(names)}')
        if len({aliases[cell][p] for p in SIGNAL_PINS if aliases[cell][p]}) < 3:
            problems.append(f'{cell}: A, B, Y must map to distinct physical terminals')
    return problems


def crosscheck_placement(placed: Path, rows: list[dict[str, str]]) -> dict[str, str]:
    found = re.findall(r'^use\s+(\S+)\s+(\S+)(?:\s|$)', placed.read_text(), re.M)
    if len(found) != EXPECTED_GATES or len(set(found)) != EXPECTED_GATES:
        raise ValueError(f'Expected {EXPECTED_GATES} unique placed instances, found {len(found)}')
    placement_types = {instance: cell for cell, instance in found}
    seen = set()
    for row in rows:
        name = row['magic_instance']
        if name in seen:
            raise ValueError(f'Duplicate placement_map instance {name}')
        seen.add(name)
        if placement_types.get(name) != row['cell']:
            raise ValueError(f'Layout instance {name!r} is missing or has wrong cell type')
    if set(placement_types) != seen:
        raise ValueError(f'Placement CSV and .mag instance names disagree: {set(placement_types)^seen}')
    return placement_types


def validate_design(rows: list[dict[str, str]], connections: list[dict[str, str]]) -> None:
    if len(rows) != EXPECTED_GATES or len(connections) != EXPECTED_GATES:
        raise ValueError(f'Expected {EXPECTED_GATES} gates in placement and connections files')
    xmap = {row['xschem_instance']: row for row in rows}
    for row in connections:
        ref = xmap.get(row['Xschem Instance'])
        if ref is None:
            raise ValueError(f'Missing Xschem instance {row["Xschem Instance"]} in placement_map')
        for csv_key, map_key in [('Logic Output', 'logic_output'), ('Input A', 'input_a'), ('Input B', 'input_b')]:
            if row[csv_key].strip().lower() != ref[map_key].strip().lower():
                raise ValueError(f'Stale placement mapping for {ref["magic_instance"]}: {csv_key} disagrees')


def build_nets(rows: list[dict[str, str]], aliases: dict[str, dict[str, str]]) -> dict[str, list[tuple[str, str]]]:
    nets = defaultdict(list)
    drivers = defaultdict(list)
    for row in rows:
        inst, cell, output = row['magic_instance'], row['cell'], row['logic_output']
        drivers[output].append(inst)
        nets[output].append((inst, aliases[cell]['Y']))
        for role, key in (('A', 'input_a'), ('B', 'input_b')):
            nets[row[key]].append((inst, aliases[cell][role]))
    if any(len(v) > 1 for v in drivers.values()):
        raise ValueError(f'Duplicate logical drivers: { {n: ds for n,ds in drivers.items() if len(ds)>1} }')
    return dict(nets)


def write_nets(nets: dict[str, list[tuple[str, str]]], target: Path) -> list[dict]:
    included = []
    contents = [' Netlist File', '']
    for netname, pins in nets.items():
        # Magic's router requires at least two terminals. Primary output
        # endpoints and power/ground will be integrated in later stages.
        if len(pins) < 2:
            continue
        if netname.upper() in {'GND', 'VDD', 'VSS', 'VPWR', 'VGND'}:
            continue
        term_names = [f'{instance}/{label}' for instance, label in pins]
        if len(set(term_names)) != len(term_names):
            raise ValueError(f'Unexpected repeated terminal in {netname}: {term_names}')
        contents.extend(term_names + [''])
        included.append({'net': netname, 'terminals': term_names, 'count': len(term_names)})
    target.write_text('\n'.join(contents) + '\n')
    return included


def tcl_for_routing(rows: list[dict[str, str]]) -> str:
    minx = min(int(r['x_um']) for r in rows) - 250
    miny = min(int(r['y_um']) for r in rows) - 250
    maxx = max(int(r['x_um']) for r in rows) + 350
    maxy = max(int(r['y_um']) for r in rows) + 350
    return f'''# Experimental inter-gate routing of the 4-bit Sklansky adder.
# DO NOT interpret DRC 0 as a LVS/electrical pass. No power or IO ports yet.
if {{[file exists {CANDIDATE}.mag]}} {{error "Candidate already exists"}}
load {TOP}
select top cell
expand
box values {minx}um {miny}um {maxx}um {maxy}um
puts "ROUTER_START: {NET_NAME}.net"
route netlist {NET_NAME}
set result [catch {{route}} route_info]
puts "ROUTER_INFO: $route_info"
puts "ROUTER_ERROR_STATUS: $result"
if {{$result != 0}} {{puts "ROUTER_FAILED"; quit -noprompt}}
save {CANDIDATE}
select top cell
expand
drc style drc(full)
drc catchup
set drc_count [drc list count total]
puts "ROUTING_DRC_ERRORS: $drc_count"
# Routing may silently leave unconnected nets. Do not print PASS here.
puts "MAGIC_ROUTE_ATTEMPT_FINISHED"
quit -noprompt
'''


def unique_run_dir(base: Path) -> Path:
    base.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    for i in range(1000):
        candidate = base / (f'route_{stamp}' if i == 0 else f'route_{stamp}_{i}')
        if not candidate.exists():
            candidate.mkdir()
            return candidate
    raise ValueError('No available unique route-run directory')


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Magic inter-gate routing trial for the existing 22-gate Sklansky placement')
    ap.add_argument('--placement', type=Path, required=True, help='Directory containing Sklansky_4bit_Placed.mag and placement_map.csv')
    ap.add_argument('--connections', type=Path, default=BUNDLED_CONNECTIONS, help='Actual gate_connections.csv from the 4-bit package')
    ap.add_argument('--pin-map', type=Path, help='JSON actual pin-label mapping, if cell pins are not named A/B/Y')
    ap.add_argument('--route', action='store_true', help='Actually call Magic (default: audit and prepare routing files only)')
    ap.add_argument('--timeout', type=int, default=600, help='Magic router timeout in seconds, default 600')
    ns = ap.parse_args(argv)
    try:
        placedir = ns.placement.expanduser().resolve()
        source = placedir / (TOP + '.mag')
        csvpath = placedir / 'placement_map.csv'
        for p in (source, csvpath, ns.connections):
            if not p.is_file():
                raise ValueError(f'Required source not found: {p}')
        cells = {name: placedir / (name + '.mag') for name in CELL_KINDS}
        for p in cells.values():
            if not p.is_file():
                raise ValueError(f'Missing original placement snapshot cell {p}')
        rows = read_csv(csvpath)
        conns = read_csv(ns.connections)
        crosscheck_placement(source, rows)
        validate_design(rows, conns)
        aliases = pin_aliases(cells, ns.pin_map)
        problems = validate_pin_map(cells, aliases)
        path = unique_run_dir(placedir.parent.parent / 'routing_runs')
        for p in (source, csvpath, *cells.values()):
            shutil.copy2(p, path / p.name)
        report = {'source_placement': str(placedir), 'gate_count': len(rows),
                  'cell_pin_labels': {name: labels_from_magic(cells[name]) for name in ('AND', 'OR', 'XOR')},
                  'chosen_pin_labels': aliases, 'pin_problems': problems,
                  'source_hashes': {p.name: hash_file(p) for p in (source, *cells.values())},
                  'routing_experiment': True, 'status': 'PIN_AUDIT_ONLY', 'power_routed': False,
                  'external_io_routed': False, 'electrically_verified': False}
        (path / 'pin_audit.json').write_text(json.dumps(report, indent=2) + '\n')
        with (path / 'pin_audit.csv').open('w', newline='') as fh:
            writer = csv.writer(fh)
            writer.writerow(['cell', 'available_label', 'layer', 'line'])
            for cell in ('AND', 'OR', 'XOR'):
                for label in labels_from_magic(cells[cell]):
                    writer.writerow([cell, label['name'], label['layer'], label['line']])
        print(f'Created new, isolated routing run: {path}')
        if problems:
            for err in problems:
                print('PIN ISSUE:', err)
            print('STOP: source cells were not changed. Inspect pin_audit.csv, provide --pin-map, then retry.')
            return 2
        nets = build_nets(rows, aliases)
        routing_nets = write_nets(nets, path / (NET_NAME + '.net'))
        (path / 'routing_nets.json').write_text(json.dumps(routing_nets, indent=2) + '\n')
        (path / 'route_signals.tcl').write_text(tcl_for_routing(rows))
        report['status'] = 'ROUTE_FILES_READY'
        report['signal_nets_prepared'] = len(routing_nets)
        report['unrouted_single_terminal_nets'] = [n for n, terminals in nets.items() if len(terminals) == 1]
        report['primary_input_nets'] = sorted({n for n in nets if re.fullmatch(r'[AB][0-3]', n)})
        (path / 'pin_audit.json').write_text(json.dumps(report, indent=2) + '\n')
        print(f'Prepared {len(routing_nets)} signal nets: {sum(r["count"] for r in routing_nets)} physical gate-pin terminals')
        print('  Power (VDD/GND) and external IO pads/ports are NOT routed.')
        print(f'  Check {path / (NET_NAME + ".net")}')
        if not ns.route:
            print('  No Magic call made. Run again with --route to attempt automatic routing.')
            return 0
        magic = shutil.which('magic')
        rc = Path(os.environ.get('MAGIC_RC', '/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc'))
        if not magic:
            raise ValueError('Magic is not installed. Run in your EE431 Docker container.')
        if not rc.is_file():
            raise ValueError(f'Magic SKY130 configuration missing: {rc}')
        with (path / 'magic_routing.log').open('w') as log:
            try:
                proc = subprocess.run([magic, '-dnull', '-noconsole', '-rcfile', str(rc)],
                                      input=(path / 'route_signals.tcl').read_text(), text=True, cwd=path,
                                      stdout=log, stderr=subprocess.STDOUT, timeout=ns.timeout, check=False)
            except subprocess.TimeoutExpired as exc:
                raise ValueError(f'Magic router exceeded {ns.timeout}s; see {path / "magic_routing.log"}') from exc
        output = (path / 'magic_routing.log').read_text()
        marker = re.search(r'^ROUTING_DRC_ERRORS:\s*(\d+)\s*$', output, re.M)
        report['magic_return_code'] = proc.returncode
        report['drc_errors'] = int(marker.group(1)) if marker else None
        report['route_status'] = 'ATTEMPTED_NOT_LVS_VERIFIED'
        (path / 'pin_audit.json').write_text(json.dumps(report, indent=2) + '\n')
        if proc.returncode or 'MAGIC_ROUTE_ATTEMPT_FINISHED' not in output or not marker:
            raise ValueError(f'Magic routing incomplete. Review {path / "magic_routing.log"}')
        candidate = path / (CANDIDATE + '.mag')
        if not candidate.is_file():
            raise ValueError(f'Magic finished without saving candidate layout: {candidate}')
        if marker.group(1) != '0':
            raise ValueError(f'Routing produced {marker.group(1)} DRC errors; inspect candidate {candidate}')
        # Preserve gate identities, independent of how many metal segments were generated.
        crosscheck_placement(candidate, rows)
        print(f'Routing candidate generated and DRC reported 0: {candidate}')
        print('NOT LVS VERIFIED. Check Magic netlist connectivity/shorts; add primary IO + power; run full-adder LVS.')
        return 0
    except (OSError, ValueError, csv.Error, json.JSONDecodeError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
