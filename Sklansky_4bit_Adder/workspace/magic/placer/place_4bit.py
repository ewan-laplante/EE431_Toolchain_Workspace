#!/usr/bin/env python3
"""Place a 4-bit CircuitVerse Sklansky adder in Magic with named hierarchy.

No electrical connections are created. User-owned source cells are copied, never edited.
Only the three top-level AND/OR/XOR gate types are instantiated; hierarchical
NAND, NOR and inverter cells are resolved by Magic from the same snapshot.
"""
from __future__ import annotations

import argparse
import collections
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

HERE = Path(__file__).resolve().parent
TYPE_TO_CELL = {'AndGate': 'AND', 'OrGate': 'OR', 'XorGate': 'XOR'}
REQUIRED_CELLS = ('AND', 'OR', 'XOR', 'NAND', 'NOR', 'inverter')
GATE_COUNT = 22
TOP = 'Sklansky_4bit_Placed'


def canonical(value: str) -> str:
    return ''.join(ch for ch in value.replace('&', 'and').lower() if ch.isalnum())


def instance_name(label: str) -> str:
    label = label.strip().replace('&', '_and_').replace(':', '_')
    label = re.sub(r'\s+', '', label)
    label = re.sub(r'[^A-Za-z0-9_]', '_', label)
    label = re.sub(r'_+', '_', label).strip('_')
    if not label or not re.match(r'[A-Za-z_]', label):
        label = 'CV_' + label
    return label


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def detect_workspace(explicit: Path | None) -> Path:
    if explicit:
        root = explicit.expanduser().resolve()
        if not (root / 'sch').is_dir() or not (root / 'magic' / 'cells').is_dir():
            raise ValueError(f'Not a workspace with sch/ and magic/cells/: {root}')
        return root
    for candidate in (Path.cwd(), *Path.cwd().parents, HERE, *HERE.parents):
        if (candidate / 'sch').is_dir() and (candidate / 'magic' / 'cells').is_dir():
            return candidate.resolve()
    raise ValueError('Could not auto-detect workspace. Supply --workspace /path/to/workspace')


def select_cv(workspace: Path, explicit: Path | None) -> Path:
    if explicit:
        return explicit.expanduser().resolve()
    choices = sorted((workspace / 'original_uploads').glob('*4*bit*.cv'))
    if len(choices) == 1:
        return choices[0]
    if len(choices) > 1:
        raise ValueError(f'Multiple candidate CircuitVerse files: {choices}; specify --cv')
    return HERE / 'reference' / '4bit_sklansky.cv'


def select_connections(workspace: Path, explicit: Path | None) -> Path:
    if explicit:
        return explicit.expanduser().resolve()
    for path in (workspace / 'gate_connections.csv', workspace / 'docs' / 'gate_connections.csv'):
        if path.is_file():
            return path
    return HERE / 'reference' / 'gate_connections.csv'


def parse_gates(cv: Path, connections: Path) -> list[dict]:
    raw = json.loads(cv.read_text())
    scopes = raw.get('scopes', [])
    if not scopes:
        raise ValueError(f'CircuitVerse file has no scopes: {cv}')
    scope = next((s for s in scopes if s.get('id') == raw.get('focussedCircuit')), None)
    if scope is None:
        scope = next((s for s in scopes if s.get('name') == 'Main'), scopes[0])
    raw_gates = []
    for gate_type in TYPE_TO_CELL:
        for g in scope.get(gate_type, []):
            label = str(g.get('label', '')).strip()
            node_id = g.get('customData', {}).get('nodes', {}).get('output1')
            if not label or node_id is None:
                raise ValueError(f'{gate_type} lacks a unique label or output node: {g}')
            raw_gates.append({
                'cv_label': label, 'cv_type': gate_type, 'cv_output_node': int(node_id),
                'cv_x': int(g['x']), 'cv_y': int(g['y']),
                'cell': TYPE_TO_CELL[gate_type],
            })
    if len(raw_gates) != GATE_COUNT:
        raise ValueError(f'Expected {GATE_COUNT} 4-bit CV gates, found {len(raw_gates)}')
    by_key = collections.defaultdict(list)
    for gate in raw_gates:
        by_key[(gate['cell'], canonical(gate['cv_label']))].append(gate)

    with connections.open(newline='') as fh:
        rows = list(csv.DictReader(fh))
    if len(rows) != GATE_COUNT:
        raise ValueError(f'Expected {GATE_COUNT} gate connections, found {len(rows)}')
    assigned = []
    used_names = set()
    used_cv_ids = set()
    for row in rows:
        if not row.get('Logic Output') or not row.get('Xschem Instance'):
            raise ValueError(f'Missing required connection fields: {row}')
        cell = {'AndGate': 'AND', 'OrGate': 'OR', 'XorGate': 'XOR'}.get(row.get('Gate Type'))
        if not cell:
            raise ValueError(f'Unsupported gate type in CSV: {row.get("Gate Type")}')
        key = (cell, canonical(row['Logic Output']))
        choices = by_key.get(key, [])
        if len(choices) != 1:
            raise ValueError(f'Cannot uniquely match CSV output {row["Logic Output"]!r} to CV gate; matches={len(choices)}')
        gate = dict(choices[0])
        if gate['cv_output_node'] in used_cv_ids:
            raise ValueError(f'Duplicate CV gate: {key}')
        used_cv_ids.add(gate['cv_output_node'])
        name = instance_name(gate['cv_label'])
        if name in used_names:
            name = f'{name}_N{gate["cv_output_node"]}'
        if name in used_names:
            raise ValueError(f'Duplicate instance identifier: {name}')
        used_names.add(name)
        gate.update({
            'magic_instance': name, 'xschem_instance': row['Xschem Instance'],
            'logic_output': row['Logic Output'], 'input_a': row['Input A'],
            'input_b': row['Input B'],
        })
        assigned.append(gate)
    if len(used_cv_ids) != GATE_COUNT:
        raise ValueError('Not all CircuitVerse gates were matched')
    return assigned


def validate_xschem(workspace: Path, gates: list[dict]) -> str:
    schematic = workspace / 'sch' / 'Sklansky_4bit_custom_SKY130.sch'
    if not schematic.is_file():
        raise ValueError(f'Missing 4-bit schematic: {schematic}')
    found = {}
    pattern = re.compile(r'^C \{(AND|OR|XOR)\.sym\} .*?\{name=(x\d+)(?:\s|\})', re.M)
    for cell, name in pattern.findall(schematic.read_text()):
        if name in found:
            raise ValueError(f'Duplicate Xschem instance {name}')
        found[name] = cell
    expected = {g['xschem_instance']: g['cell'] for g in gates}
    if found != expected:
        missing = sorted(set(expected) - set(found))
        extra = sorted(set(found) - set(expected))
        wrong = {n: (found[n], expected[n]) for n in (set(found) & set(expected)) if found[n] != expected[n]}
        raise ValueError(f'Xschem gate mapping differs from CSV: missing={missing}, extra={extra}, wrong_types={wrong}. Use matching sources.')
    return str(schematic)


def topo_stages(gates: list[dict]) -> None:
    produced = {}
    for gate in gates:
        n = gate['logic_output'].strip().lower()
        if n in produced:
            raise ValueError(f'Multiple gates drive logic output {gate["logic_output"]}')
        produced[n] = gate
    visiting = set()
    finished = set()

    def calc(gate: dict) -> int:
        ident = gate['magic_instance']
        if ident in finished:
            return gate['stage']
        if ident in visiting:
            raise ValueError(f'Cycle in gate connection graph: {ident}')
        visiting.add(ident)
        upstream = [produced[n] for n in (gate['input_a'].strip().lower(), gate['input_b'].strip().lower()) if n in produced]
        gate['stage'] = 1 + max((calc(g) for g in upstream), default=-1)
        visiting.remove(ident)
        finished.add(ident)
        return gate['stage']

    for g in gates:
        calc(g)


def check_cells(source: Path) -> list[dict]:
    hashes = []
    names = set(REQUIRED_CELLS)
    for cell in REQUIRED_CELLS:
        path = source / (cell + '.mag')
        if not path.is_file():
            raise ValueError(f'Missing verified Magic cell: {path}')
        contents = path.read_text()
        if not contents.startswith('magic'):
            raise ValueError(f'Not a Magic .mag file: {path}')
        for child in re.findall(r'^use\s+(\S+)', contents, re.M):
            if child not in names:
                raise ValueError(f'{cell}.mag uses unknown subcell {child!r}; provide its .mag file before placing')
        hashes.append({'file': cell + '.mag', 'sha256': sha256(path), 'source': str(path)})
    return hashes


def generate_tcl(gates: list[dict], x_pitch: int, y_pitch: int) -> str:
    stages = collections.defaultdict(list)
    for g in gates:
        stages[g['stage']].append(g)
    tallest = max(len(gs) for gs in stages.values())
    lines = [
        '# Auto-generated by Sklansky4MagicPlacement. PLACEMENT ONLY: no routing.',
        '# Cells have been copied locally. Never run this over an existing layout.',
        f'if {{[file exists {TOP}.mag]}} {{ error "Output layout already exists; refusing to overwrite" }}',
        f'load {TOP}',
    ]
    # Preserve placement visual hierarchy; row order approximates the CV bit order.
    for stage in sorted(stages):
        ordered = sorted(stages[stage], key=lambda g: (-g['cv_x'], g['cv_y'], g['magic_instance']))
        for row, g in enumerate(ordered):
            g['x_um'] = stage * x_pitch
            g['y_um'] = (tallest - 1 - row) * y_pitch
            g['row'] = row
            x, y = g['x_um'], g['y_um']
            lines.extend([
                f'# CV {g["cv_label"]} / Xschem {g["xschem_instance"]} / output {g["logic_output"]}',
                f'box values {x}um {y}um {x+1}um {y+1}um',
                f'set newinst [getcell {g["cell"]} child ll parent ll]',
                'if {$newinst eq ""} { error "Magic getcell returned no instance" }',
                f'identify {g["magic_instance"]}',
                f'puts "PLACED {g["magic_instance"]} {g["cell"]} stage={stage} xy={x},{y}um"',
            ])
    lines.extend([
        f'save {TOP}',
        'select top cell',
        'expand',
        'drc style drc(full)',
        'box values -500um -200um 1400um 1100um',
        'drc check',
        'drc catchup',
        'set drc_errors [drc list count total]',
        'puts "PLACEMENT_DRC_ERRORS: $drc_errors"',
        'if {$drc_errors > 0} { error "Placement DRC errors remain; see Magic output" }',
        'puts "MAGIC_PLACEMENT_OK"',
        'quit -noprompt',
    ])
    return '\n'.join(lines) + '\n'


def verify_layout(layout: Path, gates: list[dict]) -> None:
    if not layout.is_file():
        raise ValueError(f'Magic returned success but no layout saved: {layout}')
    found = re.findall(r'^use\s+(\S+)\s+(\S+)(?:\s|$)', layout.read_text(), re.M)
    expected = {(g['cell'], g['magic_instance']) for g in gates}
    if len(found) != len(expected) or set(found) != expected:
        raise ValueError(f'Saved layout instance mismatch (found {len(found)}): missing={expected - set(found)}, extra={set(found) - expected}')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Place the 22 real 4-bit Sklansky CircuitVerse gates in Magic; no routing')
    parser.add_argument('--workspace', type=Path, help='Existing 4-bit workspace containing sch/ and magic/cells/')
    parser.add_argument('--cv', type=Path, help='CircuitVerse .cv source (defaults to workspace original_uploads or bundled file)')
    parser.add_argument('--connections', type=Path, help='Gate connection CSV (defaults to workspace file or bundled reference)')
    parser.add_argument('--output-dir', type=Path, help='New empty run directory (refuses overwrite)')
    parser.add_argument('--pitch-x', type=int, default=150, help='Column pitch in microns (default 150)')
    parser.add_argument('--pitch-y', type=int, default=100, help='Row pitch in microns (default 100)')
    parser.add_argument('--no-magic', action='store_true', help='Only produce Magic Tcl and mapping; do not run Magic')
    args = parser.parse_args(argv)
    try:
        if args.pitch_x < 20 or args.pitch_y < 20:
            raise ValueError('Pitch must be >= 20 microns')
        workspace = detect_workspace(args.workspace)
        cv = select_cv(workspace, args.cv)
        connections = select_connections(workspace, args.connections)
        gates = parse_gates(cv, connections)
        topo_stages(gates)
        schematic = validate_xschem(workspace, gates)
        hashes = check_cells(workspace / 'magic' / 'cells')
        if args.output_dir:
            target = args.output_dir.expanduser().resolve()
        else:
            now = datetime.now().strftime('%Y%m%d_%H%M%S')
            target = workspace / 'magic' / 'automation' / 'placement_runs' / f'placed_{now}'
            if target.exists():
                for suffix in range(2, 1000):
                    alternate = target.with_name(f'{target.name}_{suffix}')
                    if not alternate.exists():
                        target = alternate
                        break
        target.mkdir(parents=True, exist_ok=False)
        for cell in REQUIRED_CELLS:
            shutil.copy2(workspace / 'magic' / 'cells' / (cell + '.mag'), target / (cell + '.mag'))
        tcl = generate_tcl(gates, args.pitch_x, args.pitch_y)
        (target / 'place_all.tcl').write_text(tcl)
        (target / 'placement_map.csv').write_text('')
        fields = ['magic_instance', 'cv_label', 'cv_type', 'cv_output_node', 'xschem_instance', 'cell',
                  'logic_output', 'input_a', 'input_b', 'stage', 'row', 'x_um', 'y_um', 'cv_x', 'cv_y']
        with (target / 'placement_map.csv').open('w', newline='') as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            writer.writerows({key: gate.get(key) for key in fields} for gate in gates)
        manifest = {
            'top_cell': TOP, 'gate_count': len(gates), 'by_cell': dict(collections.Counter(g['cell'] for g in gates)),
            'stages': max(g['stage'] for g in gates) + 1,
            'cv_file': str(cv), 'cv_sha256': sha256(cv),
            'gate_connections': str(connections), 'connections_sha256': sha256(connections),
            'xschem_schematic': schematic, 'xschem_sha256': sha256(Path(schematic)),
            'cell_files': hashes, 'pitch_um': [args.pitch_x, args.pitch_y],
            'status': 'GENERATED_ONLY', 'routed': False, 'lvs_verified': False,
        }
        manifest_path = target / 'placement_manifest.json'
        manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
        print(f'Prepared {len(gates)} CircuitVerse gates in {target}', flush=True)
        print(f'  Types: {manifest["by_cell"]}', flush=True)
        print(f'  Dependency stages: {manifest["stages"]}', flush=True)
        print('  Named placement map: placement_map.csv', flush=True)
        print('  Source cell .mag files were copied without modification.', flush=True)
        if args.no_magic:
            print('  Magic NOT run; generated place_all.tcl only.')
            return 0
        magic = shutil.which('magic')
        if not magic:
            raise ValueError('Magic executable missing. Run inside the EE431 Docker container or use --no-magic.')
        rc = Path(os.environ.get('MAGIC_RC', '/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc'))
        if not rc.is_file():
            raise ValueError(f'SKY130 Magic rcfile missing: {rc}')
        command = [magic, '-dnull', '-noconsole', '-rcfile', str(rc)]
        with (target / 'magic_placement.log').open('w') as log:
            proc = subprocess.run(command, input=tcl, text=True, stdout=log, stderr=subprocess.STDOUT,
                                  cwd=target, check=False)
        log_text = (target / 'magic_placement.log').read_text()
        if proc.returncode != 0 or 'MAGIC_PLACEMENT_OK' not in log_text:
            raise ValueError(f'Magic placement failed (exit {proc.returncode}); inspect {target / "magic_placement.log"}')
        verify_layout(target / (TOP + '.mag'), gates)
        # Ensure the user can open the output without a separate copy of the source library.
        for cell_info in hashes:
            actual = sha256(target / cell_info['file'])
            if actual != cell_info['sha256']:
                raise ValueError(f'Magic modified source copy of {cell_info["file"]}; inspect before reuse')
        manifest['status'] = 'PLACED_DRC_0'
        manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
        print(f'PASS: all {GATE_COUNT} named instances placed; top-level DRC 0.', flush=True)
        print(f'  Layout: {target / (TOP + ".mag")}', flush=True)
        print(f'  Map: {target / "placement_map.csv"}', flush=True)
        print('  This is a placement only: no signal or power routing, no full-adder LVS.', flush=True)
        return 0
    except (OSError, ValueError, json.JSONDecodeError, csv.Error) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
