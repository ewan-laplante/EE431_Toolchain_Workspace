"""Run local EDA and simulation stages in separately cancellable process groups."""
from __future__ import annotations

import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import sys
import threading
import time

from .circuit import CircuitError

JOBS = {}
LOCK = threading.RLock()
ALLOWED = {'all', 'netlist', 'simulate', 'verify'}


def _root(path):
    root = Path(path).expanduser().resolve()
    if (root / 'workspace').is_dir():
        root = root / 'workspace'
    if not (root / 'scripts/run_simulation.sh').is_file():
        raise CircuitError('This workspace has no scripts/run_simulation.sh runner. Create a testbench first.')
    return root


def _launch(root, command, logs, *, mode, stage, cwd=None, result_path=None):
    with LOCK:
        running = any(record['root'] == str(root) and record['process'].poll() is None
                      for record in JOBS.values())
        if running:
            raise CircuitError('An EDA or simulation step is already running in this workspace.')
        job_id = secrets.token_urlsafe(18)
        logs.mkdir(exist_ok=True)
        path = logs / ('logicforge_job_' + job_id + '.log')
        with path.open('wb') as output:
            proc = subprocess.Popen(command, cwd=cwd or root, stdin=subprocess.DEVNULL,
                                    stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
        JOBS[job_id] = {'root': str(root), 'process': proc, 'log': path, 'mode': mode,
                        'stage': stage, 'started': time.monotonic(), 'cancelled': False,
                        'results': result_path}
    return status(job_id)


def start(workspace, mode='quick', stage='all'):
    root = _root(workspace)
    if stage not in ALLOWED:
        raise CircuitError('Stage must be netlist, simulate, verify or all')
    metadata = root / 'docs/sim_modes.json'
    if not metadata.is_file():
        raise CircuitError('No docs/sim_modes.json. Add a testbench first.')
    modes = json.loads(metadata.read_text())
    if mode not in modes:
        raise CircuitError('Mode not found: ' + mode + ' (available: ' + ', '.join(modes) + ')')
    return _launch(root, ['bash', str(root / 'scripts/run_simulation.sh'), mode, stage],
                   root / 'simulation_results', mode=mode, stage=stage)


def start_physical(workspace, stage='all'):
    from .eda_workspace import APPLICATION
    from .physical_flow import STAGES, physical_workspace
    root = physical_workspace(workspace)
    if stage not in STAGES:
        raise CircuitError('Physical stage must be all, route, verify or simulate')
    return _launch(root, [sys.executable, '-B', '-m', 'logicforge.physical_flow',
                          str(root), '--stage', stage], root / 'logs',
                   mode='physical', stage=stage, cwd=APPLICATION,
                   result_path=root / 'eda-status.json')


def status(job_id):
    with LOCK:
        record = JOBS.get(job_id)
        if not record:
            raise CircuitError('Unknown job. The server may have restarted.')
        proc = record['process']
        code = proc.poll()
        elapsed = record['ended'] = record.get('ended', time.monotonic()) if code is not None else time.monotonic()
        if code is None:
            record.pop('ended', None)
        state = 'RUNNING' if code is None else 'CANCELLED' if record['cancelled'] else 'PASS' if code == 0 else 'FAIL'
    tail = ''
    if record['log'].is_file():
        with record['log'].open('rb') as stream:
            stream.seek(0, os.SEEK_END)
            stream.seek(max(0, stream.tell() - 18000))
            tail = stream.read().decode('utf-8', errors='replace')
    result = {'job_id': job_id, 'status': state, 'exit_code': code,
              'pid': proc.pid if code is None else None, 'stage': record['stage'],
              'mode': record['mode'], 'workspace': record['root'], 'log_file': str(record['log']),
              'elapsed_seconds': round(elapsed - record['started'], 1), 'log_tail': tail}
    if record['results'] and record['results'].is_file():
        values = json.loads(record['results'].read_text())
        if state == 'CANCELLED':
            values = {name: ({**value, 'status': 'CANCELLED'} if value.get('status') == 'RUNNING' else value)
                      for name, value in values.items()}
        result['results'] = values
    return result


def _finish_cancel(process):
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def stop(job_id):
    with LOCK:
        record = JOBS.get(job_id)
        if not record:
            raise CircuitError('Unknown job')
        proc = record['process']
        if not record['cancelled'] and proc.poll() is None:
            record['cancelled'] = True
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            threading.Thread(target=_finish_cancel, args=(proc,), daemon=True).start()
    return status(job_id)
