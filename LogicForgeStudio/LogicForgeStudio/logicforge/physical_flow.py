"""Execute and report the independent stages in a generated EDA workspace."""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import shutil
import sys

from .circuit import CircuitError
from .eda_workspace import PROJECT, write_json
from .physical_router import TOP, place_route
from .physical_verify import extracted_connectivity, magic_runner, netgen_lvs, process_directory, tool_environment

STAGES = ('all', 'route', 'verify', 'simulate')


def physical_workspace(path: str | Path) -> Path:
    root = Path(path).expanduser().resolve()
    if not root.is_relative_to(PROJECT) or not (root / 'eda.json').is_file():
        raise CircuitError('Choose a generated physical workspace inside LogicForgeStudio')
    return root


def _read(root: Path, path: str) -> dict:
    return json.loads((root / path).read_text())


def _verify(root: Path, graph: dict, top: str, pdk: Path, env: dict,
            run_magic, progress, expected: dict) -> None:
    print('Running independent full-chip Magic DRC and extraction', flush=True)
    magic = root / 'magic'
    final = magic / 'verification'
    final.mkdir(exist_ok=True)
    for suffix in ('*.mag', '*.ext', '*_report.txt', 'layout.spice', 'connectivity.json', 'netgen.log'):
        for previous in final.glob(suffix):
            previous.unlink()
    for source in magic.glob('*.mag'):
        shutil.copy2(source, final / source.name)
    if not (final / (top + '.mag')).is_file():
        raise CircuitError(f'Layout {top}.mag is missing. Run placement and routing first.')
    log = final / 'magic.log'
    try:
        run_magic(final, top, [], log, extract=True)
    except CircuitError as exc:
        stage = 'extraction' if 'extraction' in str(exc) else 'drc'
        if stage == 'extraction':
            progress('drc', 'PASS', violations=0, report=str(log))
        progress(stage, 'FAIL', message=str(exc), report=str(log))
        raise
    progress('drc', 'PASS', violations=0, report=str(log))
    progress('extraction', 'PASS', report=str(final / 'layout.spice'))

    try:
        check = extracted_connectivity(final / (top + '.ext'), expected,
                                       external={p['name'] for p in graph['ports']})
    except CircuitError as exc:
        progress('connectivity', 'FAIL', message=str(exc))
        raise
    check['coverage'] = 'all physical terminals and external ports' if expected else 'external ports and independent LVS'
    report = final / 'connectivity.json'
    write_json(report, check)
    progress('connectivity', 'PASS', **{k: v for k, v in check.items() if k != 'status'}, report=str(report))

    print('Running independent Netgen LVS against the staged reference', flush=True)
    shutil.copy2(root / 'netlists' / 'reference.spice', final / 'reference.spice')
    try:
        result = netgen_lvs(final, pdk, env, layout_file='layout.spice', layout_top=top,
                            reference_file='reference.spice', reference_top=graph['name'])
    except CircuitError as exc:
        progress('lvs', 'FAIL', message=str(exc), report=str(final / 'lvs_report.txt'))
        raise
    progress('lvs', 'PASS', verdict=result['verdict'], report=result['report'])


def _resume_route(root: Path, graph: dict, run_magic, progress) -> dict | None:
    magic = root / 'magic'
    planned = magic / 'checkpoints/route-plan.json'
    saved = magic / 'checkpoints/placement.mag'
    tcl = magic / 'route.tcl'
    if not all(p.is_file() for p in (planned, saved, tcl)):
        return None
    data = json.loads(planned.read_text())
    digest = hashlib.sha256((root / 'connectivity.json').read_bytes()).hexdigest()
    if data.pop('connectivity_sha256', None) != digest:
        raise CircuitError('Saved placement belongs to different connectivity. Run route without --resume.')
    if data.pop('script_sha256', None) != hashlib.sha256(tcl.read_bytes()).hexdigest():
        raise CircuitError('Saved routing script changed. Run route without --resume.')
    shutil.copy2(saved, magic / (TOP + '.mag'))
    run_magic(magic, TOP, [], magic / 'placement_drc.log')
    progress('placement', 'PASS', instances=data['instances'], violations=0)
    run_magic(magic, TOP, tcl.read_text().splitlines(), magic / 'route_drc.log', extract=True)
    extracted_connectivity(magic / (TOP + '.ext'), data['expected'],
                           external={p['name'] for p in graph['ports']})
    shutil.copy2(magic / (TOP + '.mag'), magic / 'checkpoints/routed.mag')
    return data


def run_workflow(path: str | Path, stage: str = 'all', *, resume=False) -> dict:
    if stage not in STAGES:
        raise CircuitError('Physical stage must be all, route, verify, or simulate')
    root = physical_workspace(path)
    control = root / 'eda-status.json'
    with (root / '.eda.lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise CircuitError('An EDA job is already active in this workspace') from exc
        return _run(root, control, stage, resume)


def _run(root: Path, control: Path, stage: str, resume: bool) -> dict:
    graph = _read(root, 'connectivity.json')
    config = _read(root, 'eda.json')
    statuses = _read(root, 'eda-status.json')
    pdk = process_directory(config['process'])
    env = tool_environment(root, pdk)
    magic = magic_runner(pdk, env)
    imported = config.get('layout_top')
    route_result = root / 'magic' / 'route-result.json'
    failures = []

    def progress(name, state, **details):
        statuses[name] = {'status': state, **details}
        write_json(control, statuses)
        print(f'{name}: {state}', flush=True)

    if stage == 'route' and imported:
        raise CircuitError('This workspace contains an imported layout. Run the verify stage.')
    if stage in ('all', 'route') and not imported:
        for prior in ('placement', 'routing', 'drc', 'extraction', 'connectivity', 'lvs'):
            statuses.pop(prior, None)
        route_result.unlink(missing_ok=True)
        progress('placement', 'RUNNING')
        try:
            route = _resume_route(root, graph, magic, progress) if resume else None
            if route is None:
                route = place_route(root, graph, config, magic, extracted_connectivity, progress)
            write_json(route_result, route)
            progress('routing', 'PASS', nets=route['nets'], instances=route['instances'],
                     report=str(root / 'magic' / 'route_drc.log'))
        except (CircuitError, OSError, ValueError) as exc:
            failure_stage = 'routing' if statuses['placement']['status'] == 'PASS' else 'placement'
            failures.append(str(exc))
            progress(failure_stage, 'FAIL', message=str(exc))

    if stage in ('all', 'verify'):
        for prior in ('drc', 'extraction', 'connectivity', 'lvs'):
            statuses.pop(prior, None)
        if imported or route_result.is_file():
            route = {} if imported else json.loads(route_result.read_text())
            try:
                progress('drc', 'RUNNING')
                _verify(root, graph, imported or route['top'], pdk, env, magic, progress,
                        route.get('expected', {}))
            except (CircuitError, OSError, ValueError) as exc:
                failures.append(str(exc))
        else:
            message = 'Run place and route successfully before independent layout verification'
            progress('drc', 'BLOCKED', message=message)
            if stage == 'verify':
                failures.append(message)

    if stage in ('all', 'simulate'):
        from .physical_simulation import run_simulation
        progress('simulation', 'RUNNING')
        try:
            result = run_simulation(root, graph, pdk)
            progress('simulation', 'PASS', **{k: v for k, v in result.items() if k != 'status'})
        except (CircuitError, OSError, ValueError) as exc:
            failures.append(str(exc))
            progress('simulation', 'FAIL', message=str(exc),
                     report=str(root / 'simulation/ngspice.log'))

    if failures:
        raise CircuitError(' | '.join(failures))
    return statuses


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workspace', type=Path)
    parser.add_argument('--stage', default='all', choices=STAGES)
    parser.add_argument('--resume', action='store_true', help='Replay the saved DRC-clean placement and route plan')
    args = parser.parse_args(argv)
    try:
        run_workflow(args.workspace, args.stage, resume=args.resume)
    except (CircuitError, OSError, ValueError) as exc:
        print(f'EDA workflow failed: {exc}', file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
