"""Strict CircuitVerse combinational-netlist loader and Boolean evaluator.

No assumptions about adders or bus widths. Reject unsupported elements and wiring.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json, re, collections


class CircuitError(ValueError):
    pass


KINDS = {
    'AndGate': ('AND', lambda a: int(all(a))),
    'OrGate': ('OR', lambda a: int(any(a))),
    'XorGate': ('XOR', lambda a: sum(a) % 2),
    'NandGate': ('NAND', lambda a: int(not all(a))),
    'NorGate': ('NOR', lambda a: int(not any(a))),
    'XnorGate': ('XNOR', lambda a: int(sum(a) % 2 == 0)),
    'NotGate': ('Inverter', lambda a: 1-a[0]),
    'Buffer': ('BUF', lambda a: a[0]),
}


def normalize(value: str) -> str:
    """Normalize bracket bus indexes and whitespace while retaining underscores."""
    s = str(value).strip().replace(' ', '')
    s = re.sub(r'\[([0-9]+)\]', r'\1', s)
    s = re.sub(r'[^A-Za-z0-9_]', '_', s)
    return s.strip('_')


@dataclass
class Gate:
    kind: str
    output: int
    inputs: tuple[int, ...]
    label: str
    depth: int = 0


@dataclass
class Circuit:
    name: str
    source: Path
    inputs: dict[int, str]
    outputs: dict[str, int]
    gates: list[Gate]
    net_names: dict[int, str]
    net_depth: dict[int, int]

    @property
    def input_pins(self) -> list[str]:
        return list(self.inputs.values())

    @property
    def output_pins(self) -> list[str]:
        return list(self.outputs.keys())

    def evaluate(self, bits: dict[str, int], capture_nets=False):
        missing = set(self.input_pins) - set(bits)
        if missing:
            raise CircuitError(f'Missing input values: {sorted(missing)}')
        vals = {n: int(bool(bits[name])) for n, name in self.inputs.items()}
        for gate in self.gates:
            vals[gate.output] = KINDS[gate.kind][1]([vals[n] for n in gate.inputs])
        outs = {name: vals[n] for name, n in self.outputs.items()}
        return (outs, vals) if capture_nets else outs


def parse_cv(path: str | Path) -> Circuit:
    p = Path(path).expanduser().resolve()
    try:
        project = json.loads(p.read_text(encoding='utf-8'))
    except Exception as ex:
        raise CircuitError(f'Cannot read CircuitVerse JSON: {ex}') from ex
    scopes = project.get('scopes', [])
    if len(scopes) != 1 or scopes[0].get('SubCircuit'):
        from .hierarchy import prepare_project
        project, hierarchy = prepare_project(p)
        scopes = project['scopes']
    s = scopes[0]
    nodes = s.get('allNodes', [])
    if not isinstance(nodes, list) or not nodes:
        raise CircuitError('Missing allNodes list')
    if any(n.get('bitWidth',1) != 1 for n in nodes):
        raise CircuitError('Multi-bit CircuitVerse nodes are not directly supported. Flatten buses into labeled 1-bit input/output pins first.')
    roots = list(range(len(nodes)))

    def find(i):
        if type(i) is not int or i < 0 or i >= len(roots):
            raise CircuitError(f'Bad CV node index: {i!r}')
        while roots[i] != i:
            roots[i] = roots[roots[i]]
            i = roots[i]
        return i

    for i, n in enumerate(nodes):
        for j in n.get('connections', []):
            a, b = find(i), find(j)
            if a != b:
                roots[b] = a
    ins = {}
    seen_in = set()
    for item in s.get('Input', []):
        label = normalize(item.get('label', ''))
        if not label or label[0].isdigit():
            raise CircuitError('Every primary input needs a unique named label (e.g. A0, Cin, Select).')
        node = find(item['customData']['nodes']['output1'])
        if label in seen_in or node in ins:
            raise CircuitError(f'Duplicate or shorted primary input: {label}')
        ins[node] = label
        seen_in.add(label)
    if not ins:
        raise CircuitError('No primary inputs found')
    if {'VDD','GND'} & set(ins.values()):
        raise CircuitError('Input labels VDD and GND are reserved for the generated Xschem power pins')

    gate_list = []
    drivers = set(ins)
    for kind in KINDS:
        for item in s.get(kind, []):
            gnodes = item.get('customData', {}).get('nodes', {})
            indices = gnodes.get('inp', gnodes.get('inputs'))
            if indices is None:
                # CircuitVerse unary gate exports use inp=[...], but allow inp1.
                indices = [gnodes['inp1']] if 'inp1' in gnodes else None
            if not isinstance(indices, list) or not indices:
                raise CircuitError(f'{kind}: missing input node indices')
            if kind in ('NotGate', 'Buffer') and len(indices) != 1:
                raise CircuitError(f'{kind}: expected one input, got {len(indices)}')
            if kind not in ('NotGate','Buffer') and len(indices) < 2:
                raise CircuitError(f'{kind}: expected >=2 inputs')
            out = find(gnodes['output1'])
            if out in drivers:
                raise CircuitError(f'{kind}: multiple drivers or primary input short at net {out}')
            drivers.add(out)
            gate_list.append(Gate(kind, out, tuple(find(i) for i in indices), normalize(item.get('label',''))))
    # CircuitVerse exports contain metadata lists; block unsupported actual primitives.
    passive = {'Input','Output','allNodes','nodes','restrictedCircuitElementsUsed', 'layout', 'verilogMetadata'}
    ignored_metadata = {'id','name'}
    for key, value in s.items():
        if key in passive or key in ignored_metadata or key in KINDS:
            continue
        if isinstance(value, list) and value:
            # Reject unsupported elements, including clocks, constant drivers, sequential devices, and hierarchy.
            if isinstance(value[0], dict) and ('objectType' in value[0] or 'customData' in value[0]):
                raise CircuitError(f'Unsupported CircuitVerse component {key} ({len(value)} instance(s)). This build supports flat combinational gate networks only.')

    outs = {}
    for item in s.get('Output', []):
        node = find(item['customData']['nodes']['inp1'])
        label = normalize(item.get('label', ''))
        if not label:
            label = next((g.label for g in gate_list if g.output == node and g.label), '')
        if not label:
            raise CircuitError('Unlabeled Output: add a label to the output component or the driving gate')
        if label in outs:
            raise CircuitError(f'Duplicate output label: {label}')
        if node not in drivers:
            raise CircuitError(f'Undriven output: {label}')
        outs[label] = node
    if not outs:
        raise CircuitError('No outputs found')

    # Kahn topological sort. Reject cycles and undriven inputs.
    available = set(ins)
    depth = {n: 0 for n in ins}
    remaining = gate_list[:]
    topo = []
    while remaining:
        ready = [g for g in remaining if all(i in available for i in g.inputs)]
        if not ready:
            bad = ', '.join(f'{g.kind}({g.label or g.output})' for g in remaining[:8])
            raise CircuitError(f'Unconnected gate input or combinational cycle: {bad}')
        for g in ready:
            g.depth = 1 + max(depth[i] for i in g.inputs)
            depth[g.output] = g.depth
            topo.append(g)
            available.add(g.output)
            remaining.remove(g)

    names = dict(ins)
    used = set(names.values())
    for j, g in enumerate(topo):
        preferred = next((name for name, net in outs.items() if net == g.output), None) or g.label or f'n{j:04d}'
        base = preferred
        suffix = 1
        while preferred in used:
            preferred = f'{base}_n{suffix}'
            suffix += 1
        names[g.output] = preferred
        used.add(preferred)
    result=Circuit(str(project.get('name') or s.get('name') or p.stem), p, ins, outs, topo, names, depth)
    if 'hierarchy' in locals():result.hierarchy=hierarchy
    return result


def infer_buses(pins: list[str]) -> dict[str, list[tuple[int,str]]]:
    """Bus grouping with index labels A0/A1, and standalone scalar pins."""
    groups = collections.defaultdict(list)
    for label in pins:
        m = re.fullmatch(r'([A-Za-z_][A-Za-z_]*)(\d+)', label)
        if m:
            groups[m.group(1)].append((int(m.group(2)), label))
        else:
            groups[label].append((0, label))
    return {k: sorted(v) for k, v in groups.items()}


def choose_buses(pins: list[str], declared: dict | None):
    if not declared:
        return infer_buses(pins)
    groups = {}
    consumed = set()
    for name, spec in declared.items():
        if isinstance(spec, int):
            indices = list(range(spec)) if spec > 1 else ([0] if name+'0' in pins else [None])
        elif isinstance(spec, list):
            indices = [int(i) for i in spec]
        elif isinstance(spec, dict):
            indices = list(range(int(spec.get('start', 0)), int(spec.get('start', 0))+int(spec['width'])))
        else:
            raise CircuitError(f'Invalid bus specification {name}: {spec!r}')
        if not indices or len(indices)>256:
            raise CircuitError(f'Bus width for {name} must be 1..256')
        bit_pins = [(i if i is not None else 0, name if i is None else f'{name}{i}') for i in indices]
        missing = [p for _, p in bit_pins if p not in pins]
        if missing:
            raise CircuitError(f'Bus {name} uses pins absent from CircuitVerse: {missing}')
        if consumed & set(p for _,p in bit_pins):
            raise CircuitError(f'Overlapping bus definitions for {name}')
        consumed.update(p for _,p in bit_pins)
        groups[name] = bit_pins
    # Unspecified CV pins remain scalar/groups, so auxiliary inputs are not lost.
    for name, signals in infer_buses([p for p in pins if p not in consumed]).items():
        if name in groups:
            raise CircuitError(f'Ambiguous bus name {name}: declare all of its bits or none')
        groups[name] = signals
    return groups


def decode_inputs(bits: dict[str,int], buses: dict[str,list[tuple[int,str]]]) -> dict[str,int]:
    result = {}
    for base, items in buses.items():
        result[base] = sum(int(bits[label]) << k for k, (_, label) in enumerate(items))
    result.update(bits)  # Allow direct scalar or flattened bit references in expressions.
    return result


def encode_outputs(values: dict[str,int], buses: dict[str,list[tuple[int,str]]]) -> dict[str,int]:
    result = {}
    for base, items in buses.items():
        if base in values:
            v = int(values[base])
            for bit, (_, pin) in enumerate(items):
                result[pin] = (v >> bit) & 1
        else:
            for _, pin in items:
                if pin in values:
                    result[pin] = int(values[pin]) & 1
    return result
