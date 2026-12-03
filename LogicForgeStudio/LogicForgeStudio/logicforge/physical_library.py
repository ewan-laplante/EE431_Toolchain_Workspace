"""Discovery and pin-checked binding of Magic cells to circuit graphs."""

from __future__ import annotations

import os
from dataclasses import dataclass, replace
from pathlib import Path

from .circuit import CircuitError, KINDS
from .connectivity import (
    _DEFAULT_PINS, _SUPPLY_NAMES, CircuitGraph, cell_identifier, circuit_identifier,
    normalize_mappings, spice_subcircuits, validate_circuit,
)
from .processes import LIB_NAMES


@dataclass(frozen=True)
class PhysicalLibrary:
    name: str
    process: str
    cells: Path
    spice: Path


@dataclass(frozen=True)
class MagicPort:
    name: str
    index: int
    role: str | None
    locations: tuple[tuple[str, tuple[int, int, int, int]], ...]


@dataclass(frozen=True)
class MagicCell:
    name: str
    path: Path
    technology: str
    ports: dict[str, MagicPort]
    children: tuple[str, ...]


def pdk_path(process: str = 'sky130A') -> Path:
    if process not in {'sky130A', 'sky130B'}:
        raise CircuitError(f'Process {process!r} is unsupported for the Magic physical workflow; select SKY130A or SKY130B')
    candidates = []
    if os.environ.get(f'{process.upper()}_ROOT'):
        candidates.append(Path(os.environ[f'{process.upper()}_ROOT']))
    if os.environ.get('PDK_ROOT'):
        root = Path(os.environ['PDK_ROOT'])
        candidates.extend((root / process, root))
    candidates.extend(Path(root) / process for root in ('/usr/local/share/pdk', '/usr/share/pdk', '/opt/pdk'))
    for candidate in candidates:
        if (candidate / 'libs.tech' / 'magic' / f'{process}.magicrc').is_file():
            return candidate.resolve()
    raise CircuitError(f'{process} Magic technology is unavailable. Set PDK_ROOT to an installed open_pdks tree')


def physical_library(process='sky130A', library='sky130_fd_sc_hd') -> PhysicalLibrary:
    cell_identifier(library, 'standard library name')
    root = pdk_path(process) / 'libs.ref' / library
    cells, spice = root / 'mag', root / 'spice' / f'{library}.spice'
    if not cells.is_dir() or not spice.is_file():
        raise CircuitError(f'{library} cell layouts and SPICE definitions are not installed for {process}')
    return PhysicalLibrary(library, process, cells, spice)


def discover_physical_libraries(process='sky130A') -> list[dict]:
    """List installed Magic/SPICE views from the selected SKY130 process."""
    root = pdk_path(process) / 'libs.ref'
    libraries = []
    for directory in sorted(root.glob('sky130_fd_sc_*')):
        if not (directory / 'spice' / f'{directory.name}.spice').is_file():
            continue
        names = sorted(cell.stem for cell in (directory / 'mag').glob('*.mag'))
        if names:
            libraries.append({'name': directory.name, 'process': process, 'count': len(names), 'cells': names})
    return libraries


def _port_role(fields: list[str]) -> str | None:
    if len(fields) > 3 and fields[3] in {'power', 'ground'}:
        return fields[3]
    if len(fields) > 4 and fields[4] in {'input', 'output', 'bidirectional'}:
        return fields[4]
    return None


def read_magic_cell(path: Path) -> MagicCell:
    """Read declared Magic ports and child dependencies without loading Tcl."""
    try:
        lines = path.read_text(encoding='utf-8').splitlines()
    except (OSError, UnicodeError) as exc:
        raise CircuitError(f'Cannot read Magic layout {path.name}: {exc}') from exc
    if not lines or lines[0].strip() != 'magic':
        raise CircuitError(f'{path.name} is not a plain Magic layout')
    technology = next((line[5:].strip() for line in lines if line.startswith('tech ')), None)
    if not technology:
        raise CircuitError(f'{path.name} has no declared Magic technology')
    cell_identifier(path.stem)
    ports: dict[str, MagicPort] = {}
    indices = {}
    children = []
    label = None
    for line in lines[1:]:
        fields = line.split()
        if not fields:
            continue
        keyword = fields[0]
        if keyword == 'use':
            if len(fields) != 3:
                raise CircuitError(f'{path.name} uses an external or malformed Magic cell path: {line[:100]}')
            children.append(cell_identifier(fields[1], 'Magic dependency'))
        elif keyword in ('rlabel', 'flabel'):
            offset = 3 if len(fields) > 2 and fields[2] == 's' else 2
            try:
                coordinates = tuple(int(value) for value in fields[offset:offset + 4])
                if len(coordinates) != 4:
                    raise ValueError('incomplete label rectangle')
                label = (fields[-1], fields[1], coordinates)
            except (IndexError, ValueError) as exc:
                raise CircuitError(f'{path.name} has a malformed Magic label: {line[:110]}') from exc
        elif keyword == 'port':
            if not label:
                raise CircuitError(f'{path.name} contains a Magic port without a label')
            name, layer, coordinates = label
            circuit_identifier(name, 'Magic port name')
            label = None
            try:
                index = int(fields[1])
            except (IndexError, ValueError) as exc:
                raise CircuitError(f'{path.name} malformed port index on {name}') from exc
            if index < 0:
                raise CircuitError(f'{path.name} has negative Magic port index {index}')
            role = _port_role(fields)
            key = name.casefold()
            previous = ports.get(key)
            if (index in indices and indices[index] != key) or (
                previous and (previous.name != name or previous.index != index or
                              previous.role and role and previous.role != role)
            ):
                raise CircuitError(f'{path.name} has ambiguous duplicate declaration of port {name} index {index}')
            locations = previous.locations if previous else ()
            indices[index] = key
            ports[key] = MagicPort(name, index, role or (previous.role if previous else None),
                                  (*locations, (layer, coordinates)))
    return MagicCell(path.stem, path, technology, ports, tuple(dict.fromkeys(children)))


def _magic_paths(directory: Path) -> dict[str, Path]:
    directory = directory.resolve()
    if not directory.is_dir():
        raise CircuitError(f'Magic library directory is unavailable: {directory.name}')
    paths = {}
    for path in sorted(directory.rglob('*')):
        if not path.is_file() or path.suffix.lower() != '.mag':
            continue
        if not path.resolve().is_relative_to(directory):
            raise CircuitError(f'Magic cell {path.name} escapes the library directory')
        key = path.stem.casefold()
        if key in paths:
            raise CircuitError(f'Magic library contains multiple cells named {path.stem}')
        paths[key] = path
    if not paths:
        raise CircuitError('Upload Magic .mag files or a ZIP containing a Magic cell library')
    return paths


def _resolve_magic_files(paths, names, process):
    layouts = {}

    def visit(requested, ancestors=()):
        key = requested.casefold()
        if key in ancestors:
            raise CircuitError(f'Magic cell dependency cycle: {" -> ".join((*ancestors, key))}')
        if key in layouts:
            return layouts[key]
        path = paths.get(key)
        if not path:
            parent = f' required by {ancestors[-1]}' if ancestors else ''
            raise CircuitError(f'Missing Magic cell {requested}.mag{parent}')
        if ancestors and path.stem != requested:
            raise CircuitError(f'Magic dependency {requested} must match filename case, but found {path.name}')
        cell = read_magic_cell(path)
        if cell.technology != process:
            raise CircuitError(f'{path.name} uses Magic technology {cell.technology}, expected {process}')
        for child in cell.children:
            visit(child, (*ancestors, key))
        layouts[key] = cell
        return cell

    for name in names:
        visit(name)
    return layouts


def _standard_pins(instance, cell):
    """Map canonical Boolean pins using the installed standard-cell port metadata."""
    keys = {name: (name,) for name in ('A', 'B') if name in instance.pins}
    expected = {
        'Y': ('output', ('X', 'Y')),
        'VDD': ('power', ('VPWR', 'VPB')),
        'GND': ('ground', ('VGND', 'VNB')),
    }
    for pin, (role, aliases) in expected.items():
        ports = tuple(name for name in aliases
                      if name.casefold() in cell.ports and cell.ports[name.casefold()].role == role)
        if not ports or (role == 'output' and len(ports) != 1):
            raise CircuitError(f'Provide an explicit pin mapping for {cell.name}; ambiguous {role} port(s)')
        keys[pin] = ports
    return keys


def _select_port_mapping(instance, cell, declaration, implicit_standard):
    mapping = declaration.get('pins') if declaration else None
    if mapping is not None:
        folded_mapping = {
            key.casefold(): tuple(pin) if isinstance(pin, list) else (pin,)
            for key, pin in mapping.items()
        }
        if set(folded_mapping) != {pin.casefold() for pin in instance.pins}:
            raise CircuitError(
                f'Mapping for {instance.subcircuit} must name exactly these SPICE pins: {", ".join(instance.pins)}'
            )
        return {pin: folded_mapping[pin.casefold()] for pin in instance.pins}
    if implicit_standard:
        return _standard_pins(instance, cell)
    return {pin: (pin,) for pin in instance.pins}


def _bindings(instance, cell, selected, declaration):
    physical_pins, physical_roles, ties = {}, {}, {}
    declared_roles = {p.casefold(): r for p, r in (declaration or {}).get('roles', {}).items()}
    if set(declared_roles) - {pin.casefold() for pin in instance.pins}:
        raise CircuitError(f'Mapping for {instance.subcircuit} declares a role for an unknown SPICE pin')
    used = set()
    for logical, names in selected.items():
        roles = set()
        matched_names = []
        for physical in names:
            key = physical.casefold()
            port = cell.ports.get(key)
            if port is None:
                raise CircuitError(
                    f'{instance.subcircuit}.{logical} maps to missing Magic port {cell.name}.{physical}. '
                    f'Available ports: {", ".join(p.name for p in cell.ports.values()) or "none"}'
                )
            if key in used:
                raise CircuitError(f'{cell.name}.{port.name} maps to multiple SPICE pins')
            used.add(key)
            matched_names.append(port.name)
            role = port.role or _SUPPLY_NAMES.get(key)
            if role is None and instance.kind and key == logical.casefold():
                role = _DEFAULT_PINS.get(logical.upper())
            declared = declared_roles.get(logical.casefold())
            if role and declared and role != declared:
                raise CircuitError(f'Mapping assigns {declared} to {logical}, but Magic declares {role} on {cell.name}.{port.name}')
            role = role or declared
            if not role:
                raise CircuitError(f'Add a Magic port direction or explicit pin role for {cell.name}.{port.name}')
            expected = instance.pin_directions.get(logical)
            if expected in ('input', 'output') and expected != role:
                raise CircuitError(f'{instance.subcircuit}.{logical} is {expected}, but {cell.name}.{port.name} is {role}')
            roles.add(role)
        if len(roles) != 1:
            raise CircuitError(f'{cell.name} has incompatible Magic port roles for SPICE pin {logical}')
        physical_pins[logical] = matched_names[0]
        physical_roles[logical] = roles.pop()
        if len(matched_names) > 1:
            if physical_roles[logical] not in {'power', 'ground'}:
                raise CircuitError(f'{cell.name}.{logical} maps a signal to multiple physical ports')
            ties[logical] = tuple(matched_names[1:])
    if used != set(cell.ports):
        missing = ', '.join(port.name for key, port in cell.ports.items() if key not in used)
        raise CircuitError(f'{instance.subcircuit} leaves Magic ports unmapped in {cell.name}: {missing}')
    return physical_pins, physical_roles, ties


def bind_library(
    graph: CircuitGraph, *, cell_dir: str | Path | None = None, process='sky130A',
    library='sky130_fd_sc_hd', mappings=None,
) -> CircuitGraph:
    """Bind every formal pin to a declared, role-compatible Magic port."""
    declarations = normalize_mappings(mappings)
    standard = cell_dir is None
    standard_library = physical_library(process, library) if standard else None
    paths = _magic_paths(standard_library.cells if standard_library else Path(cell_dir))
    selections = {}
    for instance in graph.instances:
        declaration = declarations.get(instance.subcircuit.casefold()) or declarations.get((instance.symbol or '').casefold())
        implicit_standard = False
        if graph.source == 'circuitverse':
            declaration = declarations.get(instance.kind.casefold()) or declaration
        if declaration:
            name = declaration['cell']
        elif standard and graph.source == 'circuitverse' and instance.kind in LIB_NAMES:
            name = f'{library}__{LIB_NAMES[instance.kind]}'
            implicit_standard = True
        else:
            name = instance.subcircuit
        if name.casefold() not in paths:
            raise CircuitError(
                f'Missing Magic cell {name}.mag for {instance.subcircuit}. '
                'Upload its physical cell or map the SPICE subcircuit to an installed Magic cell.'
            )
        selections[instance.name] = (name, declaration, implicit_standard)
    chosen = _resolve_magic_files(paths, (spec[0] for spec in selections.values()), process)
    standard_definitions = (
        spice_subcircuits(standard_library.spice.read_text(encoding='utf-8')) if standard_library else None
    )
    bound = []
    for instance in graph.instances:
        name, declaration, implicit_standard = selections[instance.name]
        cell = chosen[name.casefold()]
        if standard_definitions is not None:
            definition = standard_definitions.get(name.casefold())
            if not definition:
                raise CircuitError(f'Installed library lacks a SPICE definition for {cell.name}')
            if {pin.casefold() for pin in definition.pins} != set(cell.ports):
                raise CircuitError(f'Installed Magic and SPICE pin declarations disagree for {cell.name}')
        selected = _select_port_mapping(instance, cell, declaration, implicit_standard)
        pins, roles, ties = _bindings(instance, cell, selected, declaration)
        bound.append(replace(instance, cell=cell.name, physical_pins=pins, physical_roles=roles,
                             physical_ties=ties, kind=(declaration or {}).get('kind') or instance.kind))
    graph = replace(graph, instances=tuple(bound), cell_files={cell.name: cell.path for cell in chosen.values()})
    return validate_circuit(graph, {i.name: i.physical_roles for i in graph.instances})


def validate_imported_layout(layout: str | Path, directory: str | Path, process='sky130A') -> dict[str, Path]:
    """Check imported Magic hierarchy and path boundaries before invoking Magic."""
    path = Path(layout).resolve()
    paths = _magic_paths(Path(directory))
    if paths.get(path.stem.casefold()) != path:
        raise CircuitError(f'Imported layout {path.name} is outside the staged Magic library')
    cells = _resolve_magic_files(paths, (path.stem,), process)
    return {cell.name: cell.path for cell in cells.values()}


def write_csv_reference(
    graph: CircuitGraph, reference_path: str | Path, *, library_spice: str | Path | None = None,
    extracted_cells: str | Path | None = None,
) -> Path:
    """Create the top-level reference from CSV wiring and separately provided cell definitions."""
    if graph.source != 'circuitverse' or not graph.ready:
        raise CircuitError('A bound CircuitVerse graph is required to create an LVS reference')
    if (library_spice is None) == (extracted_cells is None):
        raise CircuitError('Provide one installed library SPICE file or one cell-only Magic extraction')
    source = Path(library_spice if library_spice is not None else extracted_cells)
    definitions = spice_subcircuits(source.read_text(encoding='utf-8'))
    name = cell_identifier(graph.name, 'CircuitVerse top cell name')
    if name.casefold() in definitions:
        raise CircuitError(f'Cell reference definitions must exclude the top-level circuit {name}')
    port_nets = {}
    for port in graph.ports:
        if port.net in port_nets:
            raise CircuitError(f'CSV LVS supports one port per net; {port.name} and {port_nets[port.net]} share {port.net}')
        port_nets[port.net] = port.name
    lines = [f'.subckt {name} {" ".join(p.name for p in graph.ports)}']
    for i in graph.instances:
        subckt = definitions.get(i.cell.casefold())
        if subckt is None:
            raise CircuitError(f'Cell-only SPICE reference lacks a definition for {i.cell}')
        terminal_nets = {
            physical.casefold(): port_nets.get(i.pins[formal], i.pins[formal])
            for formal, primary in i.physical_pins.items()
            for physical in (primary, *i.physical_ties.get(formal, ()))
        }
        if set(terminal_nets) != {pin.casefold() for pin in subckt.pins}:
            raise CircuitError(f'Cell SPICE and Magic port declarations for {i.cell} disagree')
        if subckt.parameters:
            raise CircuitError(f'Parameterized cell-only reference for {i.cell} is unsupported')
        nets = (terminal_nets[pin.casefold()] for pin in subckt.pins)
        lines.append(f'{i.name} {" ".join(nets)} {subckt.name}')
    lines.append('.ends')
    from .physical_xschem import reference_definitions
    content = '\n'.join(lines) + '\n'
    content += reference_definitions(definitions, {i.cell.casefold() for i in graph.instances})
    destination = Path(reference_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(f'* CircuitVerse wiring with independent cell definitions\n{content}.end\n', encoding='utf-8')
    return destination
