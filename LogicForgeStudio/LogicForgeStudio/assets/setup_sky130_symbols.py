#!/usr/bin/env python3
"""Resolve SKY130 and built-in symbol libraries. Run from workspace root."""
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent.parent
pdk=os.environ.get('PDK','sky130A')
roots=[Path(os.environ['PDK_ROOT'])] if os.environ.get('PDK_ROOT') else []
roots += [Path(x) for x in ('/usr/local/share/pdk','/usr/share/pdk','/opt/pdk','/opt/pdks',str(Path.home()/'pdks'))]
candidates=[]
for root in roots:
    candidates += [root/pdk/'libs.tech/xschem',root/'libs.tech/xschem']
found=next((p for p in candidates if (p/'sky130_fd_pr/nfet_01v8.sym').is_file()),None)
if not found:
    sys.exit('ERROR: SKY130 Xschem transistor symbols not found. Set PDK_ROOT or install sky130A.')
rc=ROOT/'xschemrc'
old=rc.read_text() if rc.exists() else ''
start='# BEGIN CV2XSCHEM_PATHS';end='# END CV2XSCHEM_PATHS'
if start in old and end in old:old=old.split(start)[0]+old.split(end,1)[1]
base=[ROOT,ROOT/'sch',ROOT/'devices',found]
for p in [Path('/usr/local/share/xschem/xschem_library'),Path('/usr/share/xschem/xschem_library')]:
    if (p/'devices').is_dir():base.append(p)
block='\n'+start+'\nif {![info exists XSCHEM_LIBRARY_PATH]} {set XSCHEM_LIBRARY_PATH {}}\n'
for p in base:block+=f'if {{[file isdirectory {{{p}}}]}} {{append XSCHEM_LIBRARY_PATH :[file normalize {{{p}}}]}}\n'
block+=end+'\n'
rc.write_text(old.rstrip()+'\n'+block)
print('SKY130 Xschem symbols:',found)
print('Workspace xschemrc:',rc)
