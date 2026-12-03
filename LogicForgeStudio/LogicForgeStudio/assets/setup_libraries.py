#!/usr/bin/env python3
"""Configure local Xschem symbol search paths for the selected PDK.

Custom and generated standard cell symbols live in workspace/sch. External
transistor primitive symbols come from the user's installed technology PDK.
"""
import json, os
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
cfg=json.loads((ROOT/'docs/process.json').read_text())
pdk=cfg.get('pdk','')
roots=[Path(os.environ['PDK_ROOT'])] if os.environ.get('PDK_ROOT') else []
roots += [Path(x) for x in ('/usr/local/share/pdk','/usr/share/pdk','/opt/pdk','/opt/pdks')]
paths=[ROOT,ROOT/'sch',ROOT/'sch/devices',ROOT/'devices']
if cfg.get('xschem_library'):
    path=Path(cfg['xschem_library']).expanduser()
    if not path.is_dir():raise SystemExit(f'ERROR: configured Xschem library missing: {path}')
    paths.append(path.resolve())
for root in roots:
    for path in (root/pdk/'libs.tech/xschem',root/'libs.tech/xschem'):
        if path.is_dir() and path not in paths:paths.append(path)
for path in (Path('/usr/local/share/xschem/xschem_library'),Path('/usr/share/xschem/xschem_library')):
    if (path/'devices').is_dir():paths.append(path)
rc=ROOT/'xschemrc';old=rc.read_text() if rc.exists() else ''
start='# LOGICFORGE_PATHS_BEGIN';end='# LOGICFORGE_PATHS_END'
if start in old and end in old:old=old.split(start)[0]+old.split(end,1)[1]
block='\n'+start+'\nif {![info exists XSCHEM_LIBRARY_PATH]} {set XSCHEM_LIBRARY_PATH {}}\n'
for path in paths:block+=f'if {{[file isdirectory {{{path}}}]}} {{append XSCHEM_LIBRARY_PATH :[file normalize {{{path}}}]}}\n'
block+=end+'\n';rc.write_text(old.rstrip()+'\n'+block)
print('Process:',cfg['id'])
print('Symbol search paths:',*[str(p) for p in paths],sep='\n  ')
if not any('libs.tech/xschem' in str(path) for path in paths) and not cfg.get('xschem_library'):
    print('WARNING: External PDK transistor symbols not discovered. Configure PDK_ROOT or process.xschem_library.')
