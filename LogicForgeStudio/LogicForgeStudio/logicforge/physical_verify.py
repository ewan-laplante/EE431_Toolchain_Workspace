"""Magic full-chip verification, extraction, pin connectivity and Netgen LVS."""
from __future__ import annotations

from pathlib import Path
import os
import re
import shutil
import subprocess

from .circuit import CircuitError


def process_directory(process: str) -> Path:
    if process != 'sky130A':
        raise CircuitError(f'Physical flow does not support process {process!r}. Select sky130A.')
    bases = [os.environ.get('PDK_ROOT'), '/usr/local/share/pdk', '/usr/share/pdk', '/opt/pdk']
    for base in bases:
        if base:
            candidate = Path(base).expanduser() / process
            if (candidate / 'libs.tech/magic/sky130A.magicrc').is_file():
                return candidate.resolve()
    raise CircuitError('SKY130A Magic technology is missing. Set PDK_ROOT to its parent directory.')


def tool_environment(workspace: Path, pdk: Path) -> dict:
    runtime = workspace / '.runtime'
    runtime.mkdir(exist_ok=True)
    return dict(os.environ, HOME=str(runtime), TMPDIR=str(runtime),
                XDG_CONFIG_HOME=str(runtime), XDG_CACHE_HOME=str(runtime),
                PDK_ROOT=str(pdk.parent), MAGTYPE='mag')


def run_tool(args: list[str], cwd: Path, log: Path, env: dict, *,
             commands: str | None = None, timeout: int = 600) -> None:
    exe = shutil.which(args[0])
    if exe is None:
        raise CircuitError(f'{args[0]} is missing from PATH')
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open('w') as out:
        try:
            result = subprocess.run([exe, *args[1:]], cwd=cwd, env=env, input=commands,
                                    stdout=out, stderr=subprocess.STDOUT, text=True, timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            raise CircuitError(f'{args[0]} timed out after {timeout} seconds. See {log}.') from exc
    if result.returncode:
        raise CircuitError(f'{args[0]} exited with status {result.returncode}. See {log}.')


def magic_runner(pdk: Path, env: dict):
    rc = pdk / 'libs.tech/magic/sky130A.magicrc'

    def run(cwd: Path, top: str, commands: list[str], log: Path, *, extract=False):
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]*', top):
            raise CircuitError(f'Invalid Magic top cell {top!r}')
        out_spice = cwd / 'layout.spice'
        out_ext = cwd / (top + '.ext')
        if extract:
            out_spice.unlink(missing_ok=True)
            out_ext.unlink(missing_ok=True)
        verification = [f'load {{{top}}}', 'select top cell', 'expand',
                        'drc style drc(full)', 'drc check', 'drc catchup',
                        'set total [drc list count total]', 'puts "LOGICFORGE_DRC=$total"',
                        'if {$total > 0} {puts [drc listall why]}']
        if extract:
            verification.extend(['if {$total == 0} {',
                                 'extract all', 'ext2spice lvs', 'ext2spice -o layout.spice',
                                 'puts LOGICFORGE_EXTRACTED', '}'])
        script = '\n'.join(['if {[catch {', *commands, *verification,
                            '} reason]} {puts stderr "LOGICFORGE_TCL_ERROR: $reason"}',
                            'quit -noprompt', ''])
        run_tool(['magic', '-dnull', '-noconsole', '-rcfile', str(rc)], cwd, log, env, commands=script)
        output = log.read_text(errors='replace')
        status = re.findall(r'^LOGICFORGE_DRC=(\d+)$', output, re.M)
        if 'LOGICFORGE_TCL_ERROR:' in output or not status:
            raise CircuitError(f'Magic did not finish full-chip DRC. See {log}.')
        if status[-1] != '0':
            raise CircuitError(f'Magic full-chip DRC found {status[-1]} violations. See {log}.')
        if extract and ('LOGICFORGE_EXTRACTED' not in output or not out_spice.is_file()
                        or not out_ext.is_file() or out_spice.stat().st_size < 50):
            raise CircuitError(f'Magic extraction did not produce a SPICE netlist. See {log}.')
    return run


def extracted_connectivity(path: Path, expected: dict[str, list[str]], *, external: set[str]) -> dict:
    """Audit actual geometry-backed .ext equivalences, including all supply straps."""
    parents = {}
    ports = set()
    merges = []
    names = set()
    substrates = {'vsubs', 'vsub'}

    def find(name):
        root = name
        while root in parents:
            root = parents[root]
        while name != root:
            parent = parents[name]
            parents[name] = root
            name = parent
        return root

    for line in path.read_text().splitlines():
        fields = re.findall(r'"([^"]+)"', line)
        if line.startswith('port ') and fields:
            ports.add(fields[0].casefold())
        elif line.startswith('node ') and fields:
            names.add(fields[0].casefold())
        elif line.startswith('substrate ') and fields:
            call = fields[0].casefold()
            # A named top ground port can be the substrate too. Keep its
            # metal path in the audit and ignore only anonymous substrate ties.
            if call not in {n.casefold() for n in external}:
                substrates.add(call)
        elif line.startswith(('merge ', 'equiv ')) and len(fields) >= 2:
            merges.append(tuple(value.casefold() for value in fields[:2]))
    for left, right in merges:
        if not substrates.intersection((left.rsplit('/', 1)[-1], right.rsplit('/', 1)[-1])):
            names.update((left, right))
            a, b = find(left), find(right)
            if a != b:
                parents[a] = b
    issues = []
    expected_ports = {p.casefold() for p in external}
    if ports != expected_ports:
        issues.append(f'ports missing {sorted(expected_ports-ports)}; extra {sorted(ports-expected_ports)}')
    seen = {}
    for name, pins in expected.items():
        key = name.casefold()
        root = find(key)
        if key not in names and key not in ports:
            issues.append(f'missing extracted net {name}')
        if root in seen:
            issues.append(f'shorted nets {name} and {seen[root]}')
        seen[root] = name
        for pin in pins:
            if pin.casefold() not in names or find(pin.casefold()) != root:
                issues.append(f'{pin} is open from {name}')
    if issues:
        raise CircuitError('Extracted connectivity failed: ' + '; '.join(issues[:12]))
    return {'status': 'PASS', 'ports': len(ports), 'nets': len(expected),
            'pin_connections': sum(map(len, expected.values()))}


def netgen_lvs(cwd: Path, pdk: Path, env: dict, *, layout_file: str, layout_top: str,
               reference_file: str, reference_top: str) -> dict:
    setup = pdk / 'libs.tech/netgen/sky130A_setup.tcl'
    if not setup.is_file():
        raise CircuitError(f'SKY130A Netgen setup is missing at {setup}')
    report = cwd / 'lvs_report.txt'
    report.unlink(missing_ok=True)
    run_tool(['netgen', '-batch', 'lvs', f'{layout_file} {layout_top}',
              f'{reference_file} {reference_top}', str(setup), report.name],
             cwd, cwd / 'netgen.log', env)
    if not report.is_file():
        raise CircuitError(f'Netgen did not write an LVS report. See {cwd / "netgen.log"}.')
    verdicts = re.findall(r'^Final result:\s*(.+)$', report.read_text(), re.I | re.M)
    verdict = verdicts[-1].strip() if verdicts else ''
    if verdict.casefold() != 'circuits match uniquely.':
        raise CircuitError(f'Netgen LVS did not match uniquely. See {report}. {verdict}')
    return {'status': 'PASS', 'verdict': verdict, 'report': str(report)}
