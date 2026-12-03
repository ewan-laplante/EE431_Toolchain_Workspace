"""Stage Xschem dependencies and produce a transistor-level SPICE reference."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

from .circuit import CircuitError
from .connectivity import (
    CircuitGraph, SpiceSubcircuit, _spice_x, cell_identifier, parse_spice_graph, spice_subcircuits,
)
from .physical_library import pdk_path, physical_library


_COMPONENT = re.compile(r'^C[ \t]+\{(?P<symbol>[^{}\r\n]+)\}(?P<geometry>[^\r\n{}]*)\{', re.M)
_UNSAFE_XSCHEM = re.compile(
    r'\btcleval\b|@tcl\b|\b(?:spice|verilog|vhdl|tedax)_sym_def\s*=|'
    r'\b(?:spice_ignore|spice_stop)\s*=',
    re.I,
)
_DIRECT_COMMANDS = re.compile(r'^\s*\.(?:include|inc|lib|control|endc|shell|osdi|pre_osdi)\b', re.I | re.M)
_NETLIST_ERRORS = re.compile(
    r'symbol not found|unable to (?:open|load)|overlapped instance found|\berror:|'
    r'pin numbers? mismatch|mismatched pins?|mismatch between symbol and schematic', re.I,
)
_TCL_RC = """set USER_CONF_DIR $::env(LOGICFORGE_XSCHEM_CONFIG)
set XSCHEM_LIBRARY_PATH "[pwd]:${XSCHEM_SHAREDIR}/xschem_library:$::env(LOGICFORGE_XSCHEM_PDK_SYMBOLS)"
set netlist_dir $::env(LOGICFORGE_XSCHEM_NETLISTS)
"""


def _read_xschem(path: Path) -> str:
    try:
        text = path.read_text(encoding='utf-8-sig')
    except (UnicodeError, OSError) as exc:
        raise CircuitError(f'Cannot read Xschem file {path.name}: {exc}') from exc
    if not text.lstrip().startswith('v {xschem') or '\x00' in text:
        raise CircuitError(f'{path.name} is not a text Xschem schematic or symbol')
    bad = _UNSAFE_XSCHEM.search(text)
    if bad:
        raise CircuitError(f'{path.name} contains unsupported executable or netlist-changing property {bad[0]!r}')
    for section in re.finditer(r'^[GVSE]\s*\{([^}]*)\}', text, re.M):
        if section[1].strip():
            raise CircuitError(f'{path.name} contains inline simulator or schematic commands; upload a circuit schematic')
    if _DIRECT_COMMANDS.search(text):
        raise CircuitError(f'{path.name} contains an active SPICE command; upload the circuit without simulator directives')
    return text


def _xs_properties(text: str, key: str) -> str | None:
    match = re.search(r'(?<![\w])' + key + r'\s*=\s*(?:"([^"]*)"|([^\s{}]+))', text)
    return (match[1] or match[2]) if match else None


def _system_xschem_root() -> Path | None:
    candidates = []
    if os.environ.get('XSCHEM_SHAREDIR'):
        candidates.append(Path(os.environ['XSCHEM_SHAREDIR']))
    candidates.extend(Path(path) for path in ('/usr/share/xschem', '/usr/local/share/xschem'))
    for candidate in candidates:
        library = candidate / 'xschem_library'
        if (library / 'devices' / 'ipin.sym').is_file():
            return library
    return None


def _stage(schematic: Path, source_dir: Path, destination: Path, pdk_symbols: Path) -> Path:
    source_dir = source_dir.resolve()
    if not schematic.is_relative_to(source_dir):
        raise CircuitError('Primary Xschem schematic must be in the staged source directory')
    staged: dict[Path, Path] = {}
    files: dict[str, list[Path]] = {}
    for path in source_dir.rglob('*'):
        if not path.is_file() or path.suffix.lower() not in {'.sch', '.sym'}:
            continue
        if not path.resolve().is_relative_to(source_dir):
            raise CircuitError(f'Xschem dependency {path.name} escapes the source directory')
        if path.resolve().is_relative_to(destination):
            continue
        files.setdefault(path.name, []).append(path)
    system = _system_xschem_root()

    def resolve(ref: str, owner: Path, kind: str) -> Path | None:
        if any(char in ref for char in ('\n', '\r', '\x00', '\\', '$', chr(96), '[', ']', ';', '{', '}')):
            raise CircuitError(f'{owner.name} uses a dynamic Xschem dependency {ref!r}')
        name = Path(ref)
        if name.suffix.lower() != kind:
            raise CircuitError(f'{owner.name} references {ref!r}. Upload a static {kind} file')
        if not name.is_absolute() and '..' not in name.parts:
            options = (owner.parent / name, source_dir / name)
            for candidate in options:
                if candidate.is_file() and candidate.resolve().is_relative_to(source_dir):
                    return candidate
            if kind == '.sym':
                if system and ((system / name).is_file() or (system / 'devices' / name).is_file()):
                    return None
                if (pdk_symbols / name).is_file():
                    return None
        choices = files.get(name.name, ())
        if len(choices) == 1:
            return choices[0]
        if len(choices) > 1:
            paths = ', '.join(p.relative_to(source_dir).as_posix() for p in sorted(choices))
            raise CircuitError(f'{owner.name} has an ambiguous reference to {ref}. Candidates: {paths}')
        raise CircuitError(f'Missing {kind} dependency {ref} in {owner.name}. Upload the file and preserve its relative path')

    def copy(path: Path):
        if path in staged:
            return staged[path]
        relative = path.relative_to(source_dir)
        target = destination / relative
        staged[path] = relative
        text = _read_xschem(path)
        if path.suffix.lower() == '.sch':
            if _xs_properties(text, 'schematic'):
                raise CircuitError(f'{path.name} contains an instance schematic override; put the dependency on its symbol')
            count = len(re.findall(r'^C\s+', text, re.M))
            if count != len(list(_COMPONENT.finditer(text))):
                raise CircuitError(f'{path.name} contains a malformed or embedded Xschem component')

            def rewrite(match):
                ref = match['symbol']
                symbol = resolve(ref, path, '.sym')
                if symbol is None:
                    original = Path(ref)
                    if system and not (system / original).is_file() and (system / 'devices' / original).is_file():
                        ref = (Path('devices') / original).as_posix()
                else:
                    ref = copy(symbol).as_posix()
                return f'C {{{ref}}}{match["geometry"]}{{'

            text = _COMPONENT.sub(rewrite, text)
        else:
            if _COMPONENT.search(text):
                raise CircuitError(f'{path.name} contains an embedded Xschem component')
            attrs = re.search(r'^K\s*\{([^}]*)', text, re.M)
            schematic_overrides = re.findall(r'(?<![\w])schematic\s*=', text)
            if schematic_overrides and (len(schematic_overrides) != 1 or not attrs or
                                        not _xs_properties(attrs[1], 'schematic')):
                raise CircuitError(f'{path.name} contains an unsupported schematic dependency property')
            if attrs and _xs_properties(attrs[1], 'type') == 'netlist_commands':
                raise CircuitError(f'{path.name} is a simulator command block. Select the circuit schematic for routing')
            if attrs and _xs_properties(attrs[1], 'type') == 'subcircuit':
                ref = _xs_properties(attrs[1], 'schematic')
                sub = resolve(ref or path.with_suffix('.sch').name, path, '.sch')
                if sub is None:
                    raise CircuitError(f'{path.name} needs its Xschem subcircuit schematic')
                child = copy(sub)
                if ref:
                    text = re.sub(r'(?<![\w])schematic\s*=\s*(?:"[^"]*"|[^\s{}]+)',
                                  f'schematic="{child.as_posix()}"', text, count=1)
                elif child.parent != relative.parent:
                    sibling = destination / relative.with_suffix('.sch')
                    sibling.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(destination / child, sibling)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')
        return relative

    return destination / copy(schematic)


def reference_definitions(definitions: dict[str, SpiceSubcircuit], roots: set[str]) -> str:
    """Serialize only reachable subcircuits, retaining original device statements."""
    done = set()
    visiting = set()
    parts = []

    def collect(name):
        if name in done:
            return
        if name in visiting:
            raise CircuitError(f'Recursive SPICE subcircuit {name}')
        subckt = definitions.get(name)
        if subckt is None:
            raise CircuitError(f'Missing SPICE reference definition for {name}')
        visiting.add(name)
        params = (' ' + ' '.join(subckt.parameters)) if subckt.parameters else ''
        lines = [f'.subckt {subckt.name} {" ".join(subckt.pins)}{params}']
        children = set()
        for line in subckt.lines:
            if line.startswith('**'):
                continue
            if line.startswith('.') and not line.casefold().startswith(('.param ', '.parameters ', '.model ')):
                raise CircuitError(f'Unsupported active SPICE directive in {subckt.name}: {line.split()[0]}')
            if line.lower().startswith('x'):
                instance, nets, child, parameters = _spice_x(line)
                key = child.casefold()
                target = definitions.get(key)
                if target is None:
                    if not key.startswith('sky130_fd_pr__'):
                        raise CircuitError(f'{subckt.name} refers to unresolved SPICE model or subcircuit {child}')
                else:
                    if len(nets) != len(target.pins):
                        raise CircuitError(f'{subckt.name} calls {child} with {len(nets)} pins, expected {len(target.pins)}')
                    children.add(key)
                if ',' in line:
                    line = ' '.join([instance, *nets, child, *parameters])
            lines.append(line)
        lines.extend(('.ends', ''))
        parts.append('\n'.join(lines))
        for child in sorted(children):
            collect(child)
        visiting.remove(name)
        done.add(name)

    for root in sorted(roots):
        collect(root.casefold())
    return '\n'.join(parts) + '\n'



def _uploaded_spice_definitions(source_dir: Path, output_dir: Path) -> dict[str, SpiceSubcircuit]:
    definitions = {}
    for path in sorted(source_dir.rglob('*')):
        if path.is_relative_to(output_dir) or not path.is_file() or path.suffix.lower() not in {'.spice', '.sp', '.cdl'}:
            continue
        if not path.resolve().is_relative_to(source_dir):
            raise CircuitError(f'SPICE dependency {path.name} escapes the uploaded source directory')
        try:
            data = path.read_text(encoding='utf-8-sig')
        except (UnicodeError, OSError) as exc:
            raise CircuitError(f'Cannot read uploaded SPICE dependency {path.name}: {exc}') from exc
        if _DIRECT_COMMANDS.search(data):
            raise CircuitError(f'{path.name} contains simulator commands or external includes')
        source = spice_subcircuits(data)
        if not source:
            raise CircuitError(f'{path.name} declares no SPICE subcircuits')
        duplicate = source.keys() & definitions.keys()
        if duplicate:
            raise CircuitError(f'Duplicate uploaded SPICE definition: {", ".join(sorted(duplicate))}')
        definitions.update(source)
    return definitions


def load_xschem(
    schematic: str | Path, output_dir: str | Path, *, source_dir: str | Path | None = None,
    mappings=None, process='sky130A', library='sky130_fd_sc_hd', timeout=120,
) -> CircuitGraph:
    """Invoke Xschem in the staged workspace and normalize its generated SPICE."""
    executable = shutil.which('xschem')
    if not executable:
        raise CircuitError('Install Xschem or add its executable to PATH before importing a schematic')
    schematic = Path(schematic).resolve()
    output_dir = Path(output_dir).resolve()
    if not schematic.is_file() or schematic.suffix.lower() != '.sch':
        raise CircuitError('Choose an existing Xschem .sch file as the primary circuit')
    cell_identifier(schematic.stem, 'primary Xschem schematic name')
    source_dir = Path(source_dir).resolve() if source_dir else schematic.parent
    pdk_symbols = pdk_path(process) / 'libs.tech' / 'xschem'
    if output_dir == source_dir:
        raise CircuitError('Choose a separate directory for generated SPICE and Xschem staging')
    supported = _uploaded_spice_definitions(source_dir, output_dir)
    conf = output_dir / '.xschem'
    staging = output_dir / 'xschem_input'
    work_tmp = output_dir / '.tmp'
    for directory in (conf, staging, work_tmp):
        directory.mkdir(parents=True, exist_ok=True)
    entry = _stage(schematic, source_dir, staging, pdk_symbols)
    rc = output_dir / 'xschemrc'
    rc.write_text(_TCL_RC, encoding='utf-8')
    logfile = output_dir / 'xschem.log'
    netlist = output_dir / 'xschem.spice'
    netlist.unlink(missing_ok=True)
    env = {
        **os.environ, 'HOME': str(conf), 'USER_CONF_DIR': str(conf),
        'XDG_CONFIG_HOME': str(conf), 'TMPDIR': str(work_tmp),
        'LOGICFORGE_XSCHEM_CONFIG': str(conf), 'LOGICFORGE_XSCHEM_NETLISTS': str(output_dir),
        'LOGICFORGE_XSCHEM_PDK_SYMBOLS': str(pdk_symbols),
    }
    argv = [executable, '--rcfile', str(rc), '-n', '-s', '-x', '-q', '-o', str(output_dir),
            '-N', netlist.name, str(entry)]
    try:
        with logfile.open('wb') as log:
            result = subprocess.run(argv, cwd=staging, env=env, stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise CircuitError(f'Xschem netlisting exceeded {timeout} seconds. See {logfile.name}') from exc
    except OSError as exc:
        raise CircuitError(f'Cannot start Xschem: {exc}') from exc
    log_text = logfile.read_text(encoding='utf-8', errors='replace')
    errors = [line for line in log_text.splitlines() if _NETLIST_ERRORS.search(line)]
    if result.returncode or errors or not netlist.is_file():
        detail = ': ' + ' / '.join(errors[:4]) if errors else ''
        raise CircuitError(f'Xschem failed to netlist {schematic.name} (exit {result.returncode}){detail}. See {logfile.name}')
    text = netlist.read_text(encoding='utf-8')
    if _DIRECT_COMMANDS.search(text):
        raise CircuitError('Xschem generated simulator commands or external includes; upload the circuit schematic')
    standard_definitions = {}
    if library:
        try:
            standard = physical_library(process, library)
        except CircuitError:
            # Custom-cell designs can netlist on a PDK without a standard library.
            pass
        else:
            standard_definitions = spice_subcircuits(standard.spice.read_text(encoding='utf-8'))
    generated = spice_subcircuits(text)
    duplicate = generated.keys() & supported.keys()
    if duplicate:
        raise CircuitError(f'Uploaded and generated SPICE both define: {", ".join(sorted(duplicate))}')
    graph = parse_spice_graph(text, schematic.stem, mappings=mappings,
                              library_definitions=standard_definitions, support_definitions=supported)
    all_definitions = {**standard_definitions, **supported, **generated}
    reference = output_dir / 'reference.spice'
    content = reference_definitions(all_definitions, {graph.name.casefold()})
    reference.write_text(f'* Xschem transistor-level reference\n{content}.end\n', encoding='utf-8')
    warnings = tuple(line.strip() for line in log_text.splitlines() if re.search(r'\bwarning:', line, re.I))
    return replace(graph, reference=reference, source_netlist=netlist, warnings=warnings)
