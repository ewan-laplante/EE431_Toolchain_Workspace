"""Stage physical-design uploads and build self-contained LogicForge workspaces."""
from __future__ import annotations

from dataclasses import replace
from io import BytesIO
from pathlib import Path, PurePosixPath
import base64
import json
import math
import re
import shutil
import stat
import tempfile
import zipfile

from .circuit import CircuitError
from .physical_verify import magic_runner, process_directory, tool_environment
from .physical_router import TAP

APPLICATION = Path(__file__).resolve().parent.parent
PROJECT = APPLICATION.parent
OUTPUTS = APPLICATION / 'outputs' / 'eda'
MAX_UPLOAD = 36 * 1024 * 1024
MAX_EXPANDED = 80 * 1024 * 1024
SCHEMATIC_FILES = {'.sch', '.sym', '.spice', '.spi', '.cir', '.lib', '.inc'}
KNOWN_DOCUMENTS = {'.md', '.txt', '.pdf', '.png', '.jpg', '.json', '.csv'}
COMPONENT = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_. +()-]{0,127}\Z')


def write_json(path: Path, value: dict) -> None:
    pending = path.with_name(path.name + '.tmp')
    pending.write_text(json.dumps(value, indent=2) + '\n')
    pending.replace(path)


def _relative_upload_path(name: str) -> PurePosixPath:
    if not isinstance(name, str) or '\\' in name:
        raise CircuitError('Uploaded filenames must use safe relative paths')
    if len(name) > 512 or any(not COMPONENT.fullmatch(part) for part in name.split('/')):
        raise CircuitError(f'Unsafe uploaded filename {name!r}')
    return PurePosixPath(name)


def _upload(value: dict) -> tuple[PurePosixPath, bytes]:
    if not isinstance(value, dict) or not isinstance(value.get('data'), str):
        raise CircuitError('Choose a valid input file')
    name = _relative_upload_path(value.get('name'))
    if len(value['data']) > MAX_UPLOAD * 4 // 3 + 8:
        raise CircuitError(f'{name} exceeds the 36 MB per-file limit')
    try:
        body = base64.b64decode(value['data'], validate=True)
    except ValueError as exc:
        raise CircuitError(f'{name} is not a valid base64 upload') from exc
    if not body or len(body) > MAX_UPLOAD:
        raise CircuitError(f'{name} is empty or exceeds the 36 MB per-file limit')
    return name, body


class Uploads:
    def __init__(self):
        self.entries = 0
        self.expanded = 0

    def write(self, target: Path, name: PurePosixPath, data: bytes) -> Path:
        self.entries += 1
        self.expanded += len(data)
        if self.entries > 600 or self.expanded > MAX_EXPANDED:
            raise CircuitError('Uploads exceed 600 files or 80 MB after ZIP expansion')
        target = target.joinpath(*name.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_file():
            if target.read_bytes() != data:
                raise CircuitError(f'Conflicting uploads for {name}')
        else:
            target.write_bytes(data)
        return target

    def one(self, target: Path, value: dict, extensions: set[str], *,
            destination: str | None = None) -> Path:
        name, data = _upload(value)
        if name.suffix.lower() not in extensions:
            raise CircuitError(f'{name} must be one of {", ".join(sorted(extensions))}')
        return self.write(target, PurePosixPath(destination) if destination else name, data)

    def many(self, target: Path, values: list, extensions: set[str]) -> None:
        if not isinstance(values, list) or len(values) > 600:
            raise CircuitError('Dependencies must be a list of at most 600 files or ZIP archives')
        for value in values:
            name, body = _upload(value)
            if name.suffix.lower() == '.zip':
                self.archive(target, name, body, extensions)
            elif name.suffix.lower() in extensions:
                self.write(target, name, body)
            else:
                raise CircuitError(f'Unsupported dependency type {name.suffix} in {name}')

    def archive(self, target: Path, name: PurePosixPath, body: bytes, extensions: set[str]) -> None:
        try:
            with zipfile.ZipFile(BytesIO(body)) as archive:
                entries = archive.infolist()
                if len(entries) > 600 or sum(f.file_size for f in entries) > MAX_EXPANDED - self.expanded:
                    raise CircuitError(f'{name} exceeds the ZIP entry or expanded-size limit')
                members = set()
                for info in entries:
                    raw = info.filename.rstrip('/')
                    if raw.startswith('__MACOSX/') or raw.endswith('/.DS_Store'):
                        continue
                    relative = _relative_upload_path(raw)
                    mode = stat.S_IFMT(info.external_attr >> 16)
                    if mode not in (0, stat.S_IFREG, stat.S_IFDIR) or info.flag_bits & 1:
                        raise CircuitError(f'{name} contains a linked, special, or encrypted file {relative}')
                    key = relative.as_posix().casefold()
                    if key in members:
                        raise CircuitError(f'{name} contains duplicate entry {relative}')
                    members.add(key)
                    if info.is_dir() or relative.suffix.lower() in KNOWN_DOCUMENTS - extensions:
                        continue
                    if relative.suffix.lower() not in extensions:
                        raise CircuitError(f'{name} contains unsupported file {relative}')
                    self.write(target, relative, archive.read(info))
        except (zipfile.BadZipFile, NotImplementedError, RuntimeError) as exc:
            raise CircuitError(f'Cannot open ZIP archive {name}: {exc}') from exc


def _options(request: dict) -> dict:
    process = request.get('process') or 'sky130A'
    process_directory(process)
    cell_source = request.get('cell_source') or 'custom'
    if cell_source not in ('custom', 'standard'):
        raise CircuitError('Select a standard process library or custom Magic cells')
    library = request.get('library') or 'sky130_fd_sc_hd'
    routing = request.get('routing') or {}
    if not isinstance(routing, dict) or set(routing) - {'columns', 'pitch_um'}:
        raise CircuitError('Routing options are columns and pitch_um')
    cols, pitch = routing.get('columns'), routing.get('pitch_um')
    if cols is not None and (type(cols) is not int or not 1 <= cols <= 100):
        raise CircuitError('Placement columns must be a whole number from 1 to 100')
    if pitch is not None and (type(pitch) not in (int, float) or not math.isfinite(pitch)
                              or not .001 <= pitch <= 10000):
        raise CircuitError('Minimum placement pitch must be from 0.001 to 10000 µm')
    return {'process': process, 'cell_source': cell_source,
            'library': library if cell_source == 'standard' else None,
            'columns': cols, 'pitch_um': pitch or 0}


def _summarize(graph, *, errors=(), simulation_ready=False) -> dict:
    data = graph.to_dict()
    return {'name': graph.name, **data['counts'], 'power_nets': graph.power,
            'mappings': [{'subcircuit': name, **item} for name, item in sorted(data['mappings'].items())],
            'ports_detail': data['ports'], 'ready': graph.ready and not errors,
            'simulation_ready': bool(simulation_ready), 'errors': list(errors)}


def _copy_layouts(files: dict[str, Path], target: Path) -> dict[str, Path]:
    result = {}
    for name, source in files.items():
        destination = target / (name + '.mag')
        if destination.exists() and destination.read_bytes() != source.read_bytes():
            raise CircuitError(f'Conflicting physical layouts named {name}')
        if not destination.exists():
            shutil.copy2(source, destination)
        result[name] = destination
    return result


def _cell_reference(workspace: Path, graph, pdk: Path) -> Path:
    """Extract standalone uploaded cell masters separately from chip routing."""
    out = workspace / 'netlists' / 'cells'
    out.mkdir()
    _copy_layouts(graph.cell_files, out)
    magic = magic_runner(pdk, tool_environment(workspace, pdk))
    blocks = {}
    from .connectivity import spice_subcircuits
    for cell in sorted({inst.cell for inst in graph.instances}):
        magic(out, cell, [], out / f'{cell}.log', extract=True)
        for key, block in spice_subcircuits((out / 'layout.spice').read_text()).items():
            if key in blocks and blocks[key] != block:
                raise CircuitError(f'Standalone extraction produced inconsistent SPICE for {block.name}')
            blocks[key] = block
    from .physical_xschem import reference_definitions
    combined = out / 'masters.spice'
    combined.write_text('* Independent Magic cell-only extraction\n'
                        + reference_definitions(blocks, set(blocks)) + '.end\n')
    return combined


def _prepare(request: dict, workspace: Path, *, preview: bool) -> dict:
    from .connectivity import cell_identifier
    from .physical_circuit import bind_library, load_csv, load_xschem
    from .physical_library import physical_library, validate_imported_layout, write_csv_reference

    options = _options(request)
    pdk = process_directory(options['process'])
    standard = options['cell_source'] == 'standard'
    library = physical_library(options['process'], options['library']) if standard else None
    source = request.get('source')
    if source not in ('xschem', 'csv'):
        raise CircuitError('Select Xschem schematic or CircuitVerse CSV')
    for folder in ('source', 'sch', 'netlists', 'magic', 'simulation', 'logs', 'scripts'):
        (workspace / folder).mkdir(exist_ok=True)
    uploads = Uploads()
    declarations = request.get('mapping')
    if source == 'xschem':
        schematic = uploads.one(workspace / 'sch', request.get('schematic'), {'.sch'})
        uploads.many(workspace / 'sch', request.get('dependencies') or [], SCHEMATIC_FILES)
        graph = load_xschem(schematic, workspace / 'netlists', source_dir=workspace / 'sch',
                            mappings=declarations, process=options['process'],
                            **({'library': options['library']} if standard else {}))
    else:
        csv = uploads.one(workspace / 'source', request.get('csv'), {'.csv', '.cv'})
        graph = load_csv(csv, mappings=declarations, ports=request.get('ports'), power=request.get('power'))
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]*', graph.name):
            graph = replace(graph, name='logicforge_reference')

    uploads.many(workspace / 'source' / 'cells', request.get('cells') or [], {'.mag'})
    layout = None
    if request.get('layout'):
        layout = uploads.one(workspace / 'source' / 'cells', request['layout'], {'.mag'})
        cell_identifier(layout.stem, 'imported layout top cell')
    raw_graph = graph

    try:
        graph = bind_library(graph, cell_dir=None if standard else workspace / 'source' / 'cells',
                             process=options['process'], library=options['library'], mappings=declarations)
        paths = _copy_layouts(graph.cell_files, workspace / 'magic')
        if layout:
            for src in sorted((workspace / 'source' / 'cells').rglob('*.mag')):
                _copy_layouts({src.stem: src}, workspace / 'magic')
            staged_layout = workspace / 'magic' / (layout.stem + '.mag')
            validate_imported_layout(staged_layout, staged_layout.parent, options['process'])
        elif standard and options['library'] == 'sky130_fd_sc_hd':
            _copy_layouts({TAP: library.cells / (TAP + '.mag')}, workspace / 'magic')
        elif standard:
            raise CircuitError(f'Fresh routing for {options["library"]} is unsupported. Select sky130_fd_sc_hd.')
        graph = replace(graph, cell_files=paths)
    except CircuitError as exc:
        if preview:
            return {'summary': _summarize(raw_graph, errors=[str(exc)])}
        raise

    if request.get('vectors'):
        uploads.one(workspace / 'simulation', request['vectors'], {'.csv'}, destination='vectors.csv')
    if request.get('simulation') is not None:
        if not isinstance(request['simulation'], dict):
            raise CircuitError('Simulation settings must be an object')
        write_json(workspace / 'simulation/settings.json', request['simulation'])
    simulation_ready = bool(request.get('vectors')) or all(inst.kind for inst in graph.instances)
    if preview:
        return {'summary': _summarize(graph, simulation_ready=simulation_ready)}

    reference = workspace / 'netlists' / 'reference.spice'
    if source == 'csv':
        if library:
            write_csv_reference(graph, reference, library_spice=library.spice)
        else:
            write_csv_reference(graph, reference, extracted_cells=_cell_reference(workspace, graph, pdk))
    elif graph.reference != reference:
        shutil.copy2(graph.reference, reference)
    graph = replace(graph, reference=reference)
    write_json(workspace / 'connectivity.json', graph.to_dict(relative_to=workspace))
    write_json(workspace / 'cell-mappings.json', graph.to_dict()['mappings'])

    # An invalid or absent testbench does not hide a valid physical mapping.
    simulation = {'status': 'NOT_CONFIGURED'}
    if simulation_ready:
        try:
            from .physical_simulation import prepare_simulation
            prepare_simulation(workspace, graph.to_dict(relative_to=workspace), pdk)
            simulation = {'status': 'READY', 'testbench': 'simulation/quick.spice'}
        except CircuitError as exc:
            simulation = {'status': 'NOT_CONFIGURED', 'message': str(exc)}
    summary = _summarize(graph, simulation_ready=simulation['status'] == 'READY')
    write_json(workspace / 'eda-status.json', {'generation': {'status': 'PASS'}, 'simulation': simulation})
    _write_runner(workspace, graph.name, source, layout.stem if layout else None)
    write_json(workspace / 'eda.json', {**options, 'version': 1,
               'layout_top': layout.stem if layout else None, 'simulation': simulation['status']})
    return {'workspace': str(workspace), 'summary': summary}


def _write_runner(workspace: Path, circuit: str, source: str, imported: str | None) -> None:
    script = workspace / 'scripts' / 'run_eda.sh'
    script.write_text("""#!/usr/bin/env bash
set -euo pipefail
workspace=$(cd "$(dirname "$0")/.." && pwd)
app=${LOGICFORGE_APP_DIR:-$workspace}
while [[ ! -f "$app/logicforge/physical_flow.py" && "$app" != / ]]; do
    app=$(dirname "$app")
done
if [[ ! -f "$app/logicforge/physical_flow.py" ]]; then
    printf '%s\n' 'Set LOGICFORGE_APP_DIR to the LogicForgeStudio application directory.' >&2
    exit 2
fi
export PYTHONPATH="$app${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m logicforge.physical_flow "$workspace" "$@"
""")
    script.chmod(0o755)
    (workspace / 'README.md').write_text(
        f'# {circuit}\n\nSource: {source}. '
        + (f'Imported layout: {imported}.mag.\n' if imported else 'Placement uses the normalized connectivity.\n')
        + '\nRun `./scripts/run_eda.sh --stage all` from this workspace. '
        + 'The stage choices are `route`, `verify`, `simulate`, and `all`. Set `PDK_ROOT` '
        + 'to the directory containing sky130A when needed. Set `LOGICFORGE_APP_DIR` after moving this workspace.\n\n'
        + '- `sch/` holds uploaded Xschem sources.\n'
        + '- `netlists/reference.spice` is the schematic or CircuitVerse reference.\n'
        + '- `connectivity.json` and `cell-mappings.json` record ports, nets and physical bindings.\n'
        + '- `magic/` contains masters, layout, placement, route Tcl, checkpoints and verification evidence.\n'
        + '- `simulation/` contains vectors, deck, waveform and verification results.\n'
        + '- `eda-status.json` records placement, routing, DRC, extraction, connectivity, LVS and simulation separately.\n')


def prepare_workspace(request: dict, *, output_root: Path = OUTPUTS, preview=False) -> dict:
    if not isinstance(request, dict):
        raise CircuitError('Physical workflow request must be a JSON object')
    output_root = Path(output_root).resolve()
    if not output_root.is_relative_to(PROJECT):
        raise CircuitError('Physical workspaces must be under the LogicForgeStudio project')
    output_root.mkdir(parents=True, exist_ok=True)
    if preview:
        with tempfile.TemporaryDirectory(prefix='.preview-', dir=output_root) as path:
            return _prepare(request, Path(path), preview=True)
    value = request.get('name') or ''
    if not isinstance(value, str) or len(value) > 120:
        raise CircuitError('Workspace name must contain at most 120 characters')
    stem = re.sub(r'[^A-Za-z0-9_.-]+', '_', value).strip('.-_') or 'eda'
    workspace = Path(tempfile.mkdtemp(prefix=stem + '-', dir=output_root))
    try:
        return _prepare(request, workspace, preview=False)
    except (CircuitError, OSError, ValueError) as exc:
        (workspace / 'preparation_error.txt').write_text(str(exc) + '\n')
        raise CircuitError(f'{exc} See {workspace / "preparation_error.txt"}.') from exc
