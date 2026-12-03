"""Conservative gate-terminal connectivity checks for Magic ext2spice lvs output.

This is a signal-only incremental audit, NOT whole-chip LVS.  All top-level
A/B/Y pins are checked for accidental cross-signal shorts.  Each committed
signal net must have all intended terminals in one extracted node.
"""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path


def logical_pins(rows):
    pins = {}
    for row in rows:
        inst = row['magic_instance'].lower()
        for pin, field in (('a','input_a'),('b','input_b'),('y','logic_output')):
            key = (inst, pin)
            if key in pins:
                raise ValueError(f'Duplicate logical pin {key}')
            pins[key] = row[field].lower()
    return pins


def parse_spice(path: Path, expected_names: set[str]):
    logical_lines = []
    for raw in path.read_text(errors='replace').splitlines():
        ln = raw.strip()
        if not ln or ln.startswith('*') or ln.startswith(';'):
            continue
        if ln.startswith('+'):
            if not logical_lines:
                raise ValueError('SPICE continuation without preceding statement')
            logical_lines[-1] += ' ' + ln[1:].strip()
        else:
            logical_lines.append(ln)
    ports = {}
    instances = {}
    for line in logical_lines:
        bits = line.split()
        if not bits:
            continue
        if bits[0].lower() == '.subckt':
            if len(bits) < 3:
                continue
            # First parameters beginning with params: terminate the formal port list.
            p = []
            for tok in bits[2:]:
                if tok.lower().startswith('params:') or '=' in tok:
                    break
                p.append(tok.lower())
            ports[bits[1].lower()] = p
        elif bits[0][0].lower() == 'x':
            name = bits[0][1:].lower()
            if name not in expected_names:
                continue
            if name in instances:
                raise ValueError(f'Extracted SPICE has duplicate gate instance {name}')
            if len(bits) < 3:
                raise ValueError(f'Incomplete SPICE instance: {line}')
            instances[name] = bits[1:]
    nodes = {}
    missing = []
    for name in sorted(expected_names):
        if name not in instances:
            missing.append(f'Missing gate instance {name}')
            continue
        values = instances[name]
        cell = values[-1].lower()
        if cell not in ports:
            missing.append(f'No .subckt definition for cell {cell} used by {name}')
            continue
        defined = ports[cell]
        if len(values[:-1]) < len(defined):
            missing.append(f'Too few nets on {name}: cell {cell} expects {len(defined)} pins')
            continue
        for idx, pin in enumerate(defined):
            nodes[(name, pin)] = values[idx].lower()
    return nodes, missing


def check(spice_path: Path, rows, committed, external_ports=()):
    expected = logical_pins(rows)
    physical, missing = parse_spice(spice_path, {n for n, _ in expected})
    for key in expected:
        if key not in physical:
            missing.append(f'Missing extracted pin {key[0]}/{key[1]}')
    # A physical node must not contain terminals belonging to two DIFFERENT
    # logical signal nets. This detects a short even on otherwise-unrouted nets.
    grouped = defaultdict(lambda: defaultdict(list))
    for key, logical in expected.items():
        if key in physical:
            grouped[physical[key]][logical].append(f'{key[0]}/{key[1]}')
    shorts = [
        {'node': node, 'logical_nets': dict(labels)}
        for node, labels in grouped.items() if len(labels) > 1
    ]
    # Singleton gate nets are legal only when bound to a verified top-level port.
    external = {str(p).lower() for p in external_ports}
    open_nets = []
    node_for_net = {}
    for logical_net in committed:
        logical_net = logical_net.lower()
        points = [physical[k] for k, name in expected.items()
                  if name == logical_net and k in physical]
        all_points = sum(name == logical_net for name in expected.values())
        singleton_port = (all_points == 1 and len(points) == 1
                          and logical_net in external and points[0] == logical_net)
        if (len(points) != all_points or not points or
                len(set(points)) != 1 or
                (len(points) < 2 and not singleton_port)):
            open_nets.append({'net': logical_net, 'observed_nodes': sorted(set(points)),
                              'pin_count': len(points), 'expected_pin_count': all_points})
        else:
            node_for_net[logical_net] = points[0]
    # Top-level power references are considered forbidden for signal nets.
    power_nodes = {
        physical[key] for key in physical if key[1] in {'vdd', 'gnd', 'vss', 'vsub', 'vsubs'}
    }
    power_shorts = [{'net': logical, 'node': node} for logical, node in node_for_net.items()
                    if node in power_nodes]
    return {
        'passed': not (missing or shorts or open_nets or power_shorts),
        'checked_signal_nets': sorted(n.lower() for n in committed),
        'connected_nodes': node_for_net,
        'missing': missing,
        'shorts': shorts,
        'opens': open_nets,
        'power_shorts': power_shorts,
        'scope': 'signal-terminal connectivity only; NOT full LVS or full power/IO verification',
    }
