"""Format-independent connectivity for physical implementation."""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from dataclasses import dataclass, field, replace
from pathlib import Path

from .circuit import CircuitError, KINDS, parse_cv


@dataclass(frozen=True)
class Port:
    name: str
    net: str
    direction: str


@dataclass(frozen=True)
class Instance:
    name: str
    subcircuit: str
    pins: dict[str, str]
    kind: str | None = None
    cell: str | None = None
    physical_pins: dict[str, str] = field(default_factory=dict)
    physical_roles: dict[str, str] = field(default_factory=dict)
    pin_directions: dict[str, str] = field(default_factory=dict)
    physical_ties: dict[str, tuple[str, ...]] = field(default_factory=dict)
    symbol: str | None = None


@dataclass(frozen=True)
class CircuitGraph:
    name: str
    source: str
    instances: tuple[Instance, ...]
    ports: tuple[Port, ...]
    power: dict[str, str] = field(default_factory=dict)
    reference: Path | None = None
    cell_files: dict[str, Path] = field(default_factory=dict)
    source_netlist: Path | None = None
    warnings: tuple[str, ...] = ()

    @property
    def internal_nets(self) -> tuple[str, ...]:
        external = {port.net for port in self.ports} | set(self.power.values())
        return tuple(sorted({net for instance in self.instances for net in instance.pins.values()} - external))

    @property
    def ready(self) -> bool:
        return bool(self.instances and self.cell_files and all(i.cell and i.physical_roles for i in self.instances))

    def to_dict(self, relative_to: Path | None = None) -> dict:
        def path_value(path):
            if path is None:
                return None
            if relative_to and path.is_relative_to(relative_to):
                return path.relative_to(relative_to).as_posix()
            return path.as_posix()

        mappings = {
            instance.subcircuit: {
                'cell': instance.cell,
                'pins': instance.physical_pins,
                'roles': instance.physical_roles,
                'ties': instance.physical_ties,
                'kind': instance.kind,
            }
            for instance in self.instances if instance.cell
        }
        return {
            'name': self.name,
            'source': self.source,
            'reference': path_value(self.reference),
            'source_netlist': path_value(self.source_netlist),
            'instances': [
                {
                    'name': i.name, 'subcircuit': i.subcircuit, 'kind': i.kind,
                    'pins': i.pins, 'cell': i.cell, 'physical_pins': i.physical_pins,
                    'physical_roles': i.physical_roles, 'pin_directions': i.pin_directions,
                    'physical_ties': i.physical_ties, 'symbol': i.symbol,
                } for i in self.instances
            ],
            'ports': [{'name': p.name, 'net': p.net, 'direction': p.direction} for p in self.ports],
            'power': self.power,
            'internal_nets': list(self.internal_nets),
            'mappings': mappings,
            'cell_files': {name: path_value(path) for name, path in self.cell_files.items()},
            'ready': self.ready, 'warnings': list(self.warnings),
            'counts': {'instances': len(self.instances), 'ports': len(self.ports),
                       'internal_nets': len(self.internal_nets)},
        }


def graph_from_dict(data: dict, *, relative_to: Path | None = None) -> CircuitGraph:
    def resolve(value):
        if not value:
            return None
        path = Path(value)
        return relative_to / path if relative_to and not path.is_absolute() else path

    return CircuitGraph(
        name=data['name'], source=data['source'],
        instances=tuple(Instance(**{**i, 'physical_ties': {
            pin: tuple(ties) for pin, ties in i.get('physical_ties', {}).items()
        }}) for i in data['instances']),
        ports=tuple(Port(**p) for p in data['ports']),
        power=data.get('power', {}), reference=resolve(data.get('reference')),
        cell_files={name: resolve(path) for name, path in data.get('cell_files', {}).items()},
        source_netlist=resolve(data.get('source_netlist')), warnings=tuple(data.get('warnings', ())),
    )


_ID = re.compile(r'[A-Za-z0-9_!#.$:/+\-\[\]<>@%~]+')
_CELL = re.compile(r'[A-Za-z_][A-Za-z0-9_.-]*')
_ALIASES = {name.casefold(): kind for kind, (name, _) in KINDS.items()}
_ALIASES.update({kind.casefold(): kind for kind in KINDS})
_ALIASES.update({'not': 'NotGate', 'inv': 'NotGate', 'buffer': 'Buffer'})
_DEFAULT_PINS = {'A': 'input', 'B': 'input', 'Y': 'output', 'VDD': 'power', 'GND': 'ground'}
_SUPPLY_NAMES = {
    'vdd': 'power', 'vpwr': 'power', 'vcc': 'power', 'vdda': 'power', 'vccd': 'power',
    'gnd': 'ground', 'vss': 'ground', 'vgnd': 'ground', 'vssa': 'ground', 'vssd': 'ground', '0': 'ground',
}
_BINDING_LIMIT = 20000


def circuit_identifier(value: str, purpose: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise CircuitError(f'Invalid {purpose} {value!r}')
    return value


def cell_identifier(value: str, purpose: str = 'cell name') -> str:
    if not isinstance(value, str) or not _CELL.fullmatch(value):
        raise CircuitError(f'Invalid {purpose} {value!r}')
    return value


def normalize_mappings(mappings: dict | None) -> dict:
    if mappings is None:
        return {}
    if not isinstance(mappings, dict):
        raise CircuitError('Cell mappings must be an object keyed by SPICE subcircuit or CircuitVerse gate type')
    result = {}
    for key, value in mappings.items():
        cell_identifier(key, 'mapping key')
        if key.casefold() in result:
            raise CircuitError(f'Duplicate cell mapping for {key}')
        if isinstance(value, str):
            value = {'cell': value}
        if not isinstance(value, dict) or not value.get('cell'):
            raise CircuitError(f'Mapping for {key} needs a Magic cell name')
        cell_identifier(value['cell'])
        pins = value.get('pins')
        if pins is not None:
            if not isinstance(pins, dict) or not pins:
                raise CircuitError(f'Pin mapping for {key} must be an object of formal SPICE pins to Magic ports')
            for logical, physical in pins.items():
                circuit_identifier(logical, 'logical pin')
                names = physical if isinstance(physical, list) else [physical]
                if not names:
                    raise CircuitError(f'Mapping for {key}.{logical} requires a Magic port')
                for name in names:
                    circuit_identifier(name, 'physical pin')
                if len({name.casefold() for name in names}) != len(names):
                    raise CircuitError(f'Mapping for {key}.{logical} repeats a Magic port')
            if len({pin.casefold() for pin in pins}) != len(pins):
                raise CircuitError(f'Duplicate logical pins in mapping for {key}')
        roles = value.get('roles', {})
        if not isinstance(roles, dict):
            raise CircuitError(f'Pin roles for {key} must be an object')
        for pin, role in roles.items():
            circuit_identifier(pin, 'logical pin')
            if not isinstance(role, str) or role not in {'input', 'output', 'power', 'ground', 'bidirectional'}:
                raise CircuitError(f'Mapping for {key} uses unknown pin role {role!r}')
        kind = value.get('kind')
        if kind is not None and (not isinstance(kind, str) or kind not in KINDS):
            raise CircuitError(f'Mapping for {key} uses unknown Boolean gate type {kind!r}')
        result[key.casefold()] = {'cell': value['cell'], 'pins': pins, 'kind': kind, 'roles': roles}
    return result


@dataclass
class SpiceSubcircuit:
    name: str
    pins: tuple[str, ...]
    lines: list[str] = field(default_factory=list)
    parameters: tuple[str, ...] = ()
    symbol: str | None = None


def logical_spice_lines(text: str):
    """Yield SPICE statements after joining standard continuation lines."""
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith('*+'):
            if current is not None and current.startswith('**.'):
                current += ' ' + line[2:].strip()
        elif line.startswith('+'):
            if current is None or current.startswith('*'):
                raise CircuitError(f'Malformed SPICE continuation: {line[:100]}')
            current += ' ' + line[1:].strip()
        else:
            if current is not None:
                yield current
            current = line
    if current is not None:
        yield current


_SPICE_TOKEN = re.compile(r'''(?:[^\s'"{}]+|'[^']*'|"[^"]*"|\{[^{}]*\})+''')


def _spice_fields(line: str) -> list[str]:
    fields = []
    position = 0
    for match in _SPICE_TOKEN.finditer(line):
        if line[position:match.start()].strip():
            raise CircuitError(f'Malformed SPICE statement: {line[:120]}')
        token = match.group()
        if token.startswith('$') or token.startswith(';'):
            return fields
        fields.append(token)
        position = match.end()
    if line[position:].strip():
        raise CircuitError(f'Malformed SPICE statement: {line[:120]}')
    return fields


def _spice_parameters(fields: list[str]) -> tuple[list[str], tuple[str, ...]]:
    for i, token in enumerate(fields):
        if '=' in token or token.casefold() in ('params:', 'param:'):
            parameters = fields[i + 1:] if token.casefold().endswith(':') else fields[i:]
            if any('=' not in p for p in parameters):
                raise CircuitError(f'Malformed SPICE parameter assignment: {" ".join(parameters)}')
            return fields[:i], tuple(parameters)
    return fields, ()


def spice_subcircuits(text: str) -> dict[str, SpiceSubcircuit]:
    """Read definitions from SPICE, including Xschem's commented top wrapper."""
    definitions: dict[str, SpiceSubcircuit] = {}
    current: SpiceSubcircuit | None = None
    symbol = None
    for line in logical_spice_lines(text):
        if line.startswith('** sym_path:'):
            symbol = Path(line.partition(':')[2].strip()).stem
        marker = line[2:] if line.startswith('**.') else line
        first = marker.split(maxsplit=1)[0].casefold()
        if first == '.subckt':
            if current:
                raise CircuitError(f'Nested SPICE definition inside {current.name}')
            header, params = _spice_parameters(_spice_fields(marker)[1:])
            if not header:
                raise CircuitError('SPICE .subckt is missing a name')
            name, *tokens = header
            pins = _spice_nodes(tokens)
            cell_identifier(name, 'SPICE subcircuit name')
            for pin in pins:
                circuit_identifier(pin, 'SPICE formal pin')
            if name.casefold() in definitions:
                raise CircuitError(f'Duplicate SPICE subcircuit definition {name}')
            if len({pin.casefold() for pin in pins}) != len(pins):
                raise CircuitError(f'Duplicate formal pins on {name}')
            current = SpiceSubcircuit(name, tuple(pins), parameters=params, symbol=symbol)
            symbol = None
            definitions[name.casefold()] = current
        elif first == '.ends':
            if not current:
                raise CircuitError('SPICE .ends has no matching .subckt')
            name = _spice_fields(marker)[1:]
            if name and name[0].casefold() != current.name.casefold():
                raise CircuitError(f'SPICE .ends names {name[0]} while inside {current.name}')
            current = None
        elif current:
            if first == '.end':
                raise CircuitError(f'Unterminated SPICE subcircuit {current.name}')
            current.lines.append(line)
        elif first == '.global':
            raise CircuitError('Global SPICE nets require explicit schematic power ports for place-and-route')
    if current:
        raise CircuitError(f'Unterminated SPICE subcircuit {current.name}')
    return definitions


def _spice_directions(definition: SpiceSubcircuit) -> dict[str, str]:
    directions = {}
    for line in definition.lines:
        match = re.match(r'^\*\.(ipin|opin|iopin)\s+(.+)', line, re.IGNORECASE)
        if not match:
            continue
        direction = {'ipin': 'input', 'opin': 'output', 'iopin': 'bidirectional'}[match[1].lower()]
        for pin in re.split(r'[\s,]+', match[2].strip()):
            if pin.casefold() in directions and directions[pin.casefold()] != direction:
                raise CircuitError(f'Conflicting port directions for {pin}')
            directions[pin.casefold()] = direction
    return {pin: directions[pin.casefold()] for pin in definition.pins if pin.casefold() in directions}


def _spice_ports(definition: SpiceSubcircuit) -> tuple[Port, ...]:
    directions = _spice_directions(definition)
    missing = [pin for pin in definition.pins if pin not in directions]
    if missing:
        raise CircuitError(f'Add explicit Xschem input/output/bidirectional pins for: {", ".join(missing)}')
    return tuple(Port(pin, pin, directions[pin]) for pin in definition.pins)


def _spice_nodes(tokens: list[str]) -> list[str]:
    # Xschem expands vectors to comma-separated scalar port and net names.
    return [node for token in tokens for node in token.split(',')]


def _spice_x(line: str):
    fields, parameters = _spice_parameters(_spice_fields(line))
    if len(fields) < 3:
        raise CircuitError(f'Malformed SPICE subcircuit call: {line[:120]}')
    name, *tokens, cell = fields
    nets = _spice_nodes(tokens)
    circuit_identifier(name, 'SPICE instance name')
    cell_identifier(cell, 'SPICE subcircuit name')
    for net in nets:
        circuit_identifier(net, 'SPICE net')
    return name, nets, cell, parameters


def parse_spice_graph(
    text: str,
    top: str,
    *,
    mappings: dict | None = None,
    library_definitions: dict[str, SpiceSubcircuit] | None = None,
    support_definitions: dict[str, SpiceSubcircuit] | None = None,
) -> CircuitGraph:
    """Flatten logical hierarchy while preserving explicitly mapped physical leaves."""
    definitions = spice_subcircuits(text)
    leaves = normalize_mappings(mappings)
    definition = definitions.get(top.casefold())
    if definition is None:
        raise CircuitError(f'Generated SPICE has no top-level subcircuit {top}')
    ports = _spice_ports(definition)
    if not ports:
        raise CircuitError(f'Top-level schematic {top} has no declared ports')
    library_definitions = library_definitions or {}
    support_definitions = support_definitions or {}
    net_spellings: dict[str, tuple[tuple[str, str], str]] = {
        port.name.casefold(): (('', port.name.casefold()), port.name) for port in ports
    }
    instances = []
    visits = 0

    def visit(block, prefix, linked_nets, ancestors):
        nonlocal visits
        visits += 1
        if visits > _BINDING_LIMIT * 5:
            raise CircuitError('Expanded SPICE hierarchy has too many subcircuit calls')
        if block.name.casefold() in ancestors:
            raise CircuitError(f'Recursive SPICE hierarchy at {prefix or block.name}')
        if len(ancestors) >= 64:
            raise CircuitError('SPICE hierarchy exceeds 64 levels')
        if block.parameters:
            raise CircuitError(f'Parameterized hierarchy in {block.name} requires a mapped physical cell')
        seen = set()

        def scoped_net(net):
            key = net.casefold()
            if key in linked_nets:
                return linked_nets[key]
            scope = prefix if key != '0' else ''
            local = f'{scope}.{net}' if scope else net
            identity = (scope.casefold(), key)
            previous, label = net_spellings.setdefault(local.casefold(), (identity, local))
            if previous != identity:
                raise CircuitError(f'Ambiguous hierarchical net {local}; rename one of the overlapping labels')
            return label

        for line in block.lines:
            if line.startswith('*'):
                continue
            if not line.lower().startswith('x'):
                if line.lower().startswith(('.param ', '.parameters ')):
                    continue
                raise CircuitError(
                    f'Unsupported SPICE element {line.split()[0]} inside {prefix or block.name}. '
                    f'Supply a cell mapping for {block.name} when it is instantiated in a parent schematic.'
                )
            name, actuals, cell, parameters = _spice_x(line)
            identity = f'{prefix}/{name}' if prefix else name
            if name.casefold() in seen:
                raise CircuitError(f'Duplicate SPICE instance {identity}')
            seen.add(name.casefold())
            if parameters:
                raise CircuitError(f'Parameterized SPICE instance {identity} requires a fixed physical-cell variant')
            key = cell.casefold()
            child = definitions.get(key) or support_definitions.get(key) or library_definitions.get(key)
            if child is None:
                if key.startswith('sky130_fd_pr__'):
                    raise CircuitError(f'Instance {identity} is a transistor. Map its enclosing subcircuit {block.name} to a physical cell.')
                raise CircuitError(f'Instance {identity} refers to missing SPICE subcircuit {cell}')
            if len(actuals) != len(child.pins):
                raise CircuitError(
                    f'Instance {identity} of {cell} supplies {len(actuals)} pins, '
                    f'but the definition declares {len(child.pins)} ({", ".join(child.pins)})'
                )
            pin_nets = {pin: scoped_net(net) for pin, net in zip(child.pins, actuals)}
            mapped = leaves.get(key) or leaves.get((child.symbol or '').casefold())
            builtin_kind = _builtin_kind(cell)
            if mapped or builtin_kind or key in library_definitions:
                if len(instances) >= _BINDING_LIMIT:
                    raise CircuitError(f'Circuit exceeds {_BINDING_LIMIT} physical instances')
                instances.append(Instance(identity, child.name, pin_nets, (mapped or {}).get('kind') or builtin_kind,
                                          pin_directions=_spice_directions(child), symbol=child.symbol))
            else:
                visit(child, identity, {pin.casefold(): net for pin, net in pin_nets.items()},
                      (*ancestors, block.name.casefold()))

    visit(definition, '', {pin.casefold(): pin for pin in definition.pins}, ())
    if not instances:
        raise CircuitError(f'No physical gate instances found in {top}')
    power = {
        role: port.net
        for port in ports if port.direction == 'bidirectional'
        if (role := _SUPPLY_NAMES.get(port.name.casefold()))
    }
    return CircuitGraph(definition.name, 'xschem', tuple(instances), ports, power)


def _builtin_kind(subcircuit: str) -> str | None:
    name = subcircuit.casefold()
    if name in _ALIASES:
        return _ALIASES[name]
    from .processes import LIB_NAMES
    for kind, variant in LIB_NAMES.items():
        if name == f'sky130_fd_sc_hd__{variant}':
            return kind
    return None


def _csv_ports(instances: tuple[Instance, ...], ports, power: dict[str, str]) -> tuple[Port, ...]:
    produced = {inst.pins['Y'] for inst in instances}
    consumed = {inst.pins[pin] for inst in instances for pin in ('A', 'B') if pin in inst.pins}
    present = produced | consumed | set(power.values())
    if ports is None:
        result = [Port(net, net, 'input') for net in sorted(consumed - produced - set(power.values()))]
        result.extend(Port(net, net, 'output') for net in sorted(produced - consumed))
    else:
        if isinstance(ports, dict):
            ports = [
                {'name': name, 'net': name, 'direction': direction}
                for key, direction in (('inputs', 'input'), ('outputs', 'output'))
                for name in ports.get(key, ())
            ]
        if not isinstance(ports, list) or not all(isinstance(p, dict) for p in ports):
            raise CircuitError('CircuitVerse ports must be input/output lists or explicit port objects')
        result = []
        for port in ports:
            name = circuit_identifier(port.get('name'), 'CircuitVerse port name')
            net = circuit_identifier(port.get('net', name), 'CircuitVerse port net')
            direction = port.get('direction')
            if direction not in {'input', 'output', 'bidirectional', 'power', 'ground'} or net not in present:
                raise CircuitError(f'Invalid CircuitVerse port {name}: {direction} net {net}')
            result.append(Port(name, net, direction))
    for role, net in power.items():
        if not any(port.net == net for port in result):
            result.append(Port(net, net, role))
    return tuple(result)


_CSV_COLUMNS = {
    'name': ('xscheminstance', 'instance'),
    'index': ('gateindex', 'circuitversegateindex'),
    'kind': ('gatetype', 'gatekind'),
    'output': ('logicoutput', 'outputnet', 'xschemoutputnet', 'output'),
    'a': ('inputa', 'input1', 'a'),
    'b': ('inputb', 'input2', 'b'),
    'power': ('vdd', 'power'),
    'ground': ('gnd', 'ground'),
}


def _read_csv_rows(path: Path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, strict=True)
        if not reader.fieldnames:
            raise CircuitError('CircuitVerse gate CSV has no header')
        headers = {re.sub(r'[^a-z0-9]', '', key.casefold()): key for key in reader.fieldnames}
        if len(headers) != len(reader.fieldnames):
            raise CircuitError('CircuitVerse gate CSV has repeated columns')
        columns = {
            field: next((headers[key] for key in options if key in headers), None)
            for field, options in _CSV_COLUMNS.items()
        }
        if any(not columns[field] for field in ('kind', 'output', 'a')):
            raise CircuitError('Gate CSV requires gate_type, output_net and input_1 columns')
        for row in reader:
            if reader.line_num > _BINDING_LIMIT + 1:
                raise CircuitError(f'CircuitVerse CSV exceeds {_BINDING_LIMIT} gate rows')
            if None in row or any(value is None for value in row.values()):
                raise CircuitError(f'Malformed CircuitVerse CSV row {reader.line_num}')
            yield reader.line_num, {
                field: row[key].strip() if key else '' for field, key in columns.items()
            }


def load_csv(path: str | Path, *, mappings=None, ports=None, power=None) -> CircuitGraph:
    """Normalize CircuitVerse .cv projects and legacy gate-connection CSV files."""
    path = Path(path)
    supplied_power = power or {}
    if not isinstance(supplied_power, dict) or set(supplied_power) - {'power', 'ground'}:
        raise CircuitError('Power configuration must identify power and ground net names')
    supplies = {
        role: circuit_identifier(supplied_power.get(role, standard), f'CircuitVerse {role} net')
        for role, standard in (('power', 'VDD'), ('ground', 'GND'))
    }
    leaves = normalize_mappings(mappings)
    names = {}
    measures = []

    def net_name(value):
        circuit_identifier(value, 'CircuitVerse net')
        return names.setdefault(value.casefold(), value)

    def append(name, kind, inputs, output, high, low):
        expected = 1 if kind in ('NotGate', 'Buffer') else 2
        if len(inputs) != expected:
            raise CircuitError(f'{name} ({kind}) requires {expected} physical input pin(s)')
        pins = dict(zip(('A', 'B'), map(net_name, inputs)))
        pins.update(Y=net_name(output), VDD=net_name(high), GND=net_name(low))
        if name[0].lower() != 'x':
            name = f'x{name}'
        circuit_identifier(name, 'CircuitVerse instance')
        subcircuit = KINDS[kind][0]
        # Keep the canonical Boolean interface regardless of the selected cell.
        measures.append(Instance(name, subcircuit, pins, kind,
                                 pin_directions={pin: _DEFAULT_PINS[pin] for pin in pins}))

    try:
        if path.suffix.lower() == '.cv':
            circuit = parse_cv(path)
            for index, gate in enumerate(circuit.gates, 1):
                append(f'x{index}', gate.kind, [circuit.net_names[n] for n in gate.inputs],
                       circuit.net_names[gate.output], supplies['power'], supplies['ground'])
            ports = ports if ports is not None else [
                *({'name': n, 'net': n, 'direction': 'input'} for n in circuit.input_pins),
                *({'name': n, 'net': circuit.net_names[net], 'direction': 'output'} for n, net in circuit.outputs.items()),
            ]
        else:
            for row_number, row in _read_csv_rows(path):
                kind = _ALIASES.get(row['kind'].casefold())
                if not kind:
                    raise CircuitError(f'Unsupported gate type {row["kind"]!r} in CircuitVerse CSV row {row_number}')
                index = row['index']
                if index and not index.isdecimal():
                    raise CircuitError(f'Invalid gate index {index!r} in CircuitVerse CSV row {row_number}')
                name = row['name'] or (f'x{kind}_{index}' if index else f'x{row_number - 1}')
                append(name, kind, [row['a']] + ([row['b']] if row['b'] else []),
                       row['output'], row['power'] or supplies['power'], row['ground'] or supplies['ground'])
    except (OSError, UnicodeError, csv.Error) as exc:
        raise CircuitError(f'Cannot read CircuitVerse gate file: {exc}') from exc
    if not measures:
        raise CircuitError('CircuitVerse source has no gate instances')
    if len(measures) > _BINDING_LIMIT or len({i.name.casefold() for i in measures}) != len(measures):
        raise CircuitError('CircuitVerse source has too many gates or duplicate instance names')
    for role, formal in (('power', 'VDD'), ('ground', 'GND')):
        values = {instance.pins[formal] for instance in measures}
        if len(values) != 1:
            raise CircuitError(f'CircuitVerse routing requires one {role} net. Found {", ".join(sorted(values))}')
        (actual,) = values
        if role in supplied_power and supplied_power[role].casefold() != actual.casefold():
            raise CircuitError(f'Configured CircuitVerse {role} net {supplied_power[role]} disagrees with {actual}')
        supplies[role] = actual
    instances = tuple(measures)
    name = re.sub(r'[^A-Za-z0-9_.-]', '_', path.stem)
    if not name or not re.match(r'[A-Za-z_]', name):
        name = f'circuit_{name}'
    graph = CircuitGraph(name, 'circuitverse', instances, _csv_ports(instances, ports, supplies), supplies)
    for i in instances:
        declaration = leaves.get(i.kind.casefold()) or leaves.get(i.subcircuit.casefold())
        if declaration and declaration['kind'] and declaration['kind'] != i.kind:
            raise CircuitError(f'Mapping for {i.kind} declares conflicting Boolean gate type {declaration["kind"]}')
    roles = {i.name: {pin: _DEFAULT_PINS[pin] for pin in i.pins} for i in graph.instances}
    return validate_circuit(graph, roles)


def validate_circuit(graph: CircuitGraph, roles: dict[str, dict[str, str]]) -> CircuitGraph:
    """Check physical pin roles against the circuit's actual drivers and supplies."""
    supply_nets = defaultdict(set)
    drivers = defaultdict(list)
    loads = defaultdict(list)
    known_port_names = set()
    for port in graph.ports:
        name = port.name.casefold()
        if name in known_port_names:
            raise CircuitError(f'Duplicate top-level external port {port.name}')
        known_port_names.add(name)
        if port.direction == 'input':
            drivers[port.net].append(f'port {port.name}')
        elif port.direction == 'output':
            loads[port.net].append(f'port {port.name}')
        elif port.direction in ('power', 'ground'):
            supply_nets[port.direction].add(port.net)
    supply_uses = set()
    bidirectional_nets = set()
    for instance in graph.instances:
        for pin, net in instance.pins.items():
            terminal = f'{instance.name}.{pin}'
            role = roles[instance.name][pin]
            if role == 'input':
                loads[net].append(terminal)
            elif role == 'output':
                drivers[net].append(terminal)
            elif role in ('power', 'ground'):
                supply_nets[role].add(net)
                supply_uses.add(net)
            elif role == 'bidirectional':
                bidirectional_nets.add(net)
    power = {}
    for role in ('power', 'ground'):
        candidates = supply_nets[role]
        if len(candidates) != 1:
            raise CircuitError(f'Physical flow requires one {role} net. Found {", ".join(sorted(candidates)) or "none"}')
        (net,) = candidates
        hint = graph.power.get(role)
        aliases = {
            port.net for port in graph.ports
            if _SUPPLY_NAMES.get(port.name.casefold()) == role
        }
        if (hint and hint != net) or (aliases and net not in aliases):
            raise CircuitError(f'{role.title()} pins connect to {net}, expected {hint or ", ".join(sorted(aliases))}')
        if not any(port.net == net and port.direction not in ('output', 'ground' if role == 'power' else 'power')
                   for port in graph.ports):
            raise CircuitError(f'{role.title()} net {net} needs a corresponding top-level supply port')
        power[role] = net
    if power['power'] == power['ground']:
        raise CircuitError(f'Power and ground are shorted at {power["power"]}')
    for net, names in drivers.items():
        gate_drivers = [name for name in names if not name.startswith('port ')]
        if len(names) > 1 or (net in supply_uses and gate_drivers):
            raise CircuitError(f'Multiple drivers on net {net}: {", ".join(names)}')
    for net, names in loads.items():
        if net not in drivers and net not in supply_uses and net not in bidirectional_nets:
            raise CircuitError(f'Undriven signal net {net}: {", ".join(names[:5])}')
    ports = tuple(
        replace(port, direction=next((role for role, net in power.items() if port.net == net), port.direction))
        for port in graph.ports
    )
    return replace(graph, power=power, ports=ports)
