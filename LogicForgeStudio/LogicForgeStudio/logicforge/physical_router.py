"""Fresh, clearance-checked Magic placement and channel routing for SKY130.

Each terminal has a local metal2 escape and private metal3 riser. Metal4
branches run in row channels with a unique track per terminal. Metal5 trunks
carry every multi-terminal net, including both supplies. No routed macro seed
or reference-project placement is used.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import csv
import hashlib
import json
import math
import re
import shutil
import time

from .circuit import CircuitError
from .physical_geometry import (
    ESCAPES, VIAS, Master, Shape, anchors, bounds, box, local_conflict, paint,
    read_master, segment, square, stack, translate,
)

TOP = 'logicforge_layout'
TAP = 'sky130_fd_sc_hd__tapvpwrvgnd_1'
TRACK = 500
MARGIN = 500
TCL_NAME = re.compile(r'[A-Za-z0-9_.$:<>&\[\]!/-]+\Z')
CELL_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_.-]*\Z')


@dataclass(frozen=True)
class Placed:
    cell: str
    name: str
    x: int
    y: int


@dataclass
class Escape:
    x: int
    y: int
    shapes: list[Shape]


@dataclass
class Tile:
    master: Master
    offset: tuple[int, int] | None
    escapes: dict[str, Escape]


def tcl_name(value: str) -> str:
    if not TCL_NAME.fullmatch(value) or value.startswith('-'):
        raise CircuitError(f'Name {value!r} cannot be exported as a Magic port')
    return '{' + value + '}'


def _placement(path: Path, items: list[Placed], masters: dict[str, Master]) -> None:
    lines = ['magic', 'tech sky130A', 'magscale 1 2', f'timestamp {int(time.time())}']
    for inst in items:
        master_file = path.parent / (inst.cell + '.mag')
        stamp = re.search(r'^timestamp (\d+)', master_file.read_text(), re.M)
        width = ' '.join(str(2 * a) for a in masters[inst.cell].bounds)
        lines.extend((f'use {inst.cell} {inst.name}', f'timestamp {stamp[1] if stamp else 0}',
                      f'transform 1 0 {2*inst.x} 0 1 {2*inst.y}', f'box {width}'))
    path.write_text('\n'.join([*lines, '<< end >>', '']))


def _options(master: Master, pin: str, y_top: int, variant: int,
             compact: bool) -> list[Escape]:
    points = anchors(master, pin, compact)
    if variant and points:
        # Reorder existing conductor accesses; the extracted audit is retained.
        shift = variant % len(points)
        points = points[shift:] + points[:shift]
    choices = []
    for layer, x, y in points:
        recipe = ESCAPES[layer]
        if compact and layer == 'locali':
            recipe = (('viali', 8.5), ('metal1', 21), ('via1', 14), ('metal2', 18))
        for dx in (0, 120, -120, 245, -245, 370, -370, 500, -500, 625, -625):
            track_x = x + dx
            shapes = stack(recipe, x, y)
            shapes += [('metal2', segment(x, y, track_x, y, 13))]
            shapes += stack(VIAS[2], track_x, y)
            shapes += [('metal3', segment(track_x, y, track_x, y_top, 20))]
            choices.append(Escape(track_x, y, shapes))
    return choices


def _choose_escapes(master: Master, pins: list[str], y_top: int,
                    variant: int, compact: bool) -> dict[str, Escape]:
    candidates = {pin: _options(master, pin, y_top, variant, compact) for pin in pins}
    for pin, options in candidates.items():
        if not options:
            raise CircuitError(f'Physical pin {pin} has no supported poly, local interconnect or metal1/2 access')
    order = sorted(pins, key=lambda pin: len(candidates[pin]))
    picked = {}
    visited = 0

    def assign(index: int) -> bool:
        nonlocal visited
        if index == len(order):
            return True
        pin = order[index]
        for option in candidates[pin]:
            visited += 1
            if visited > 40000:
                return False
            if any(local_conflict(option.shapes, escape.shapes) for escape in picked.values()):
                continue
            if local_conflict(option.shapes, [(layer, rect) for layer in ('metal2', 'metal3')
                           for rect in master.shapes.get(layer, ()) if layer != 'metal2']):
                continue
            picked[pin] = option
            if assign(index + 1):
                return True
            del picked[pin]
        return False

    if not assign(0):
        raise CircuitError('No collision-free local terminal escape for ' + ', '.join(pins))
    return picked


def port_commands(name: str, index: int, direction: str, role: str, x: int, y: int,
                  layer: str) -> list[str]:
    name = tcl_name(name)
    port_class = direction if direction in ('input', 'output', 'bidirectional') else 'bidirectional'
    use = role if role in ('power', 'ground') else 'signal'
    return [box(square(x, y, 10)), f'label {name} center {layer}',
            f'port make {index} n', f'port class {port_class}', f'port use {use}']


def _probe(root: Path, name: str, master: Master, pins: list[str], compact: bool,
           run_magic, check_ext) -> Tile:
    """Approve a reusable terminal-escape pattern using DRC and extracted ports."""
    probe_root = root / 'checkpoints' / 'access' / name
    probe_root.mkdir(parents=True, exist_ok=True)
    for source in root.glob('*.mag'):
        if source.stem != TOP:
            shutil.copy2(source, probe_root / source.name)
    masters = {name: master}
    items = [Placed(name, 'gate', 0, 0)]
    offset = None
    if compact:
        tap = read_master(probe_root / (TAP + '.mag'))
        if master.fixed_box is None or tap.fixed_box is None:
            raise CircuitError(f'Missing abutment bounding box for {name}')
        offset = (master.fixed_box[2] - tap.fixed_box[0],
                  master.fixed_box[1] - tap.fixed_box[1])
        masters[TAP] = tap
        items.append(Placed(TAP, 'tap', *offset))
    exposed = [pin for pin in pins if not compact or pin.casefold() not in ('vpb', 'vnb')]
    y_top = master.bounds[3] + 300 + MARGIN
    last_error = None
    for trial in range(24):
        log = probe_root / f'trial_{trial:02d}.log'
        try:
            escapes = _choose_escapes(master, exposed, y_top, trial, compact)
        except CircuitError as exc:
            last_error = exc
            continue
        _placement(probe_root / 'access_probe.mag', items, masters)
        tcl = ['load access_probe', 'select top cell']
        expectations = {}
        for count, (pin, escape) in enumerate(escapes.items(), 1):
            wire = f'escape_{count}'
            tcl.extend(paint(escape.shapes))
            tcl.extend(port_commands(wire, count, 'bidirectional', 'signal', escape.x, y_top, 'metal3'))
            expectations[wire] = [f'gate/{pin}']
            if compact and pin.casefold() in ('vpwr', 'vgnd'):
                body = 'VPB' if pin.casefold() == 'vpwr' else 'VNB'
                expectations[wire].append(f'gate/{body}')
        tcl.append('save access_probe')
        try:
            run_magic(probe_root, 'access_probe', tcl, log, extract=True)
            check_ext(probe_root / 'access_probe.ext', expectations,
                      external=set(expectations))
            return Tile(master, offset, escapes)
        except CircuitError as exc:
            log.with_suffix('.error.txt').write_text(str(exc) + '\n')
            last_error = exc
    raise CircuitError(f'{name} terminal access failed Magic DRC or extraction. See {probe_root}. {last_error}')


def place_route(workspace: Path, graph: dict, settings: dict, run_magic, check_ext,
                progress) -> dict:
    root = workspace / 'magic'
    instances = graph['instances']
    if not 1 <= len(instances) <= 1000:
        raise CircuitError('Channel router supports 1 to 1000 mapped gate instances')
    process_library = settings.get('library') if settings.get('cell_source') == 'standard' else None
    masters = {}
    for inst in instances:
        name = inst['cell']
        if not isinstance(name, str) or not CELL_NAME.fullmatch(name):
            raise CircuitError(f'Invalid mapped Magic cell {name!r}')
        if name not in masters:
            masters[name] = read_master(root / (name + '.mag'))
    def pins_of(inst):
        return {physical: formal for formal, pin in inst['physical_pins'].items()
                for physical in (pin, *inst.get('physical_ties', {}).get(formal, ()))}

    if process_library != 'sky130_fd_sc_hd' and any(
            pin.casefold() in ('vpb', 'vnb') for inst in instances for pin in pins_of(inst)):
        raise CircuitError('Body-bias pin routing requires the supported SKY130 HD well tap library')
    compact = process_library == 'sky130_fd_sc_hd'
    tiles = {}
    for inst in instances:
        cell = inst['cell']
        pins = sorted(pins_of(inst))
        key = (cell, tuple(pins))
        if key not in tiles:
            print(f'Checking physical terminal access for {cell}', flush=True)
            tiles[key] = _probe(root, cell, masters[cell], pins, compact, run_magic, check_ext)
    if compact:
        masters[TAP] = read_master(root / (TAP + '.mag'))

    cols = settings.get('columns') or math.ceil(math.sqrt(len(instances)))
    pitches = []
    for tile in tiles.values():
        res = [tile.master.bounds, *(rect for e in tile.escapes.values() for _, rect in e.shapes)]
        if tile.offset:
            res.append(translate(masters[TAP].bounds, *tile.offset))
        pitches.append(bounds(res))
    x1, y1, x2, y2 = bounds(pitches)
    slots = max(len(tile.escapes) for tile in tiles.values()) * min(cols, len(instances))
    cell_width, cell_height = x2-x1 + 2*MARGIN, y2-y1 + 2*MARGIN
    user_pitch = round(settings.get('pitch_um', 0) * 100)
    pitch_x = max(cell_width, user_pitch)
    pitch_y = max(cell_height + (slots + 2)*TRACK, user_pitch)
    placed = []
    rows = []
    expectations = defaultdict(list)
    endpoints = defaultdict(list)
    shapes = []
    x_end = (min(cols, len(instances)) + 1)*pitch_x

    for index, inst in enumerate(instances):
        name = f'g{index+1:04d}'
        col, row = index % cols, index // cols
        x, y = col*pitch_x + MARGIN-x1, row*pitch_y + MARGIN-y1
        physical = pins_of(inst)
        tile = tiles[(inst['cell'], tuple(sorted(physical)))]
        placed.append(Placed(inst['cell'], name, x, y))
        rows.append([name, inst['name'], inst['cell'], x/100, y/100])
        if tile.offset:
            u, v = tile.offset
            placed.append(Placed(TAP, f'tap{index+1:04d}', x+u, y+v))
        for terminal, (pin, escape) in enumerate(tile.escapes.items()):
            formal = physical[pin]
            net = inst['pins'][formal]
            channel_y = row*pitch_y + cell_height + (1 + col*(slots//min(cols,len(instances))) + terminal)*TRACK
            tx = x+escape.x
            shapes.extend((layer, translate(rect, x, y)) for layer, rect in escape.shapes)
            escape_top = max(rect[3]-20 for layer, rect in escape.shapes if layer == 'metal3')
            shapes.append(('metal3', segment(tx, y+escape_top, tx, channel_y, 20)))
            shapes.extend(stack(VIAS[3], tx, channel_y))
            endpoints[net].append((tx, channel_y))
        for pin, formal in physical.items():
            expectations[inst['pins'][formal]].append(f'{name}/{pin}')

    ports = {p['net']: p for p in graph['ports']}
    for net in ports:
        if net not in endpoints:
            raise CircuitError(f'External port {ports[net]["name"]} has no physical connection')
    if len(ports) != len(graph['ports']):
        raise CircuitError('Multiple external port aliases on one net require explicit port consolidation')
    net_order = list(dict.fromkeys([*ports, *endpoints]))
    definitions = {}
    port_indexes = {p['net']: i for i, p in enumerate(graph['ports'], 1)}
    tcl_ports = []
    roles = {net: role for role, net in graph['power'].items()}
    for index, net in enumerate(net_order):
        pts = endpoints[net]
        nx = x_end + (index + 1)*TRACK
        ys = [p[1] for p in pts]
        for x, y in pts:
            shapes.append(('metal4', segment(x, y, nx, y, 42)))
            shapes.extend(stack(VIAS[4], nx, y))
        port = ports.get(net)
        name = port['name'] if port else f'lf_net_{index+1:05d}'
        if not port and name in {p['name'] for p in ports.values()}:
            raise CircuitError(f'Circuit port {name} collides with reserved internal route label')
        pad_y = -TRACK if port else min(ys)
        shapes.append(('metal5', segment(nx, min(min(ys), pad_y), nx, max(ys), 115)))
        if port:
            tcl_ports.extend(port_commands(name, port_indexes[net], port['direction'],
                                           roles.get(net, 'signal'), nx, pad_y, 'metal5'))
        else:
            tcl_ports.extend([box(square(nx, pad_y, 10)), f'label {tcl_name(name)} center metal5'])
        definitions[name] = expectations[net]

    with (root / 'placement.csv').open('w', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['magic_instance', 'logical_instance', 'cell', 'x_um', 'y_um'])
        writer.writerows(rows)
    placement = root / (TOP + '.mag')
    _placement(placement, placed, masters)
    run_magic(root, TOP, [f'load {TOP}', 'save'], root / 'placement_drc.log')
    shutil.copy2(placement, root / 'checkpoints' / 'placement.mag')
    progress('placement', 'PASS', instances=len(rows), drc=0)
    tcl = [f'load {TOP}', 'select top cell', *paint(shapes), *tcl_ports, f'save {TOP}']
    script = root / 'route.tcl'
    script.write_text('\n'.join(tcl) + '\n')
    result = {'top': TOP, 'expected': definitions, 'nets': len(net_order),
              'instances': len(rows), 'columns': cols, 'pitch_um': [pitch_x/100, pitch_y/100]}
    connectivity = workspace / 'connectivity.json'
    if connectivity.is_file():
        plan = root / 'checkpoints/route-plan.json'
        plan.write_text(json.dumps({**result,
            'connectivity_sha256': hashlib.sha256(connectivity.read_bytes()).hexdigest(),
            'script_sha256': hashlib.sha256(script.read_bytes()).hexdigest()}, indent=2) + '\n')
    run_magic(root, TOP, tcl, root / 'route_drc.log', extract=True)
    check_ext(root / (TOP + '.ext'), definitions, external={p['name'] for p in ports.values()})
    shutil.copy2(placement, root / 'checkpoints' / 'routed.mag')
    return result
