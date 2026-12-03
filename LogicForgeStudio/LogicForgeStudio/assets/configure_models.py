#!/usr/bin/env python3
"""Configure a generated testbench to use the selected process models.

Only replace the exact marker pair inside a generated LogicForge testbench.
Check every testbench before writing anything so one damaged file cannot
leave a mixed or partially updated set of process configurations.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
cfg = json.loads((ROOT / 'docs/process.json').read_text())
file_path = ((sys.argv[1] if len(sys.argv) > 1 else None)
             or os.environ.get('LOGICFORGE_MODEL_LIB') or cfg.get('model_library'))
if not file_path:
    relative = cfg.get('model_relative')
    pdk = cfg.get('pdk')
    roots = [Path(os.environ['PDK_ROOT'])] if os.environ.get('PDK_ROOT') else []
    roots += [Path(x) for x in ('/usr/local/share/pdk', '/usr/share/pdk', '/opt/pdk', '/opt/pdks')]
    if relative and pdk:
        file_path = next((str(p) for r in roots if (p := r / pdk / relative).is_file()), None)

if not file_path or not Path(file_path).expanduser().is_file():
    raise SystemExit('ERROR: Process SPICE model library missing. Set LOGICFORGE_MODEL_LIB, '
                     'PDK_ROOT, or pass an absolute path to configure_models.py.')
model = Path(file_path).expanduser().resolve()
# These strings are embedded in an Xschem property quoted with double quotes.
# Blindly inserting a quoted path here would corrupt the schematic property.
if any(c.isspace() for c in str(model)) or '"' in str(model):
    raise SystemExit('ERROR: Model library path contains spaces or quotes, which cannot safely '
                     'be inserted into this Xschem testbench. Use a path without whitespace.')
mode = cfg.get('model_mode', 'lib')
if mode == 'lib':
    corner = cfg.get('corner')
    if not corner:
        raise SystemExit('ERROR: .lib requires process.corner; use model_mode=include for a flat SPICE file')
    line = f'.lib {model} {corner}'
elif mode == 'include':
    line = f'.include {model}'
else:
    raise SystemExit('ERROR: model_mode must be lib or include')

modes = json.loads((ROOT / 'docs/sim_modes.json').read_text())
if not isinstance(modes, dict):
    raise SystemExit('ERROR: docs/sim_modes.json must be an object')
start = '* LOGICFORGE_MODEL_CONFIG_BEGIN'
end = '* LOGICFORGE_MODEL_CONFIG_END'
planned = []
for name, info in modes.items():
    p = ROOT / 'sch' / f"{info['testbench']}.sch"
    content = p.read_text()
    if content.count(start) != 1 or content.count(end) != 1:
        raise SystemExit(f'ERROR: expected exactly one model configuration marker pair in {p}')
    a = content.index(start)
    b = content.index(end)
    if b <= a or '\nC {' in content[a:b]:
        raise SystemExit(f'ERROR: invalid model configuration marker ordering in {p}')
    planned.append((p, content[:a] + start + '\n' + line + '\n' + content[b:]))
for path, updated in planned:
    if path.read_text() != updated:
        path.write_text(updated)
print(f'Model: {line}')
print(f'Configured {len(planned)} testbench(s).')
