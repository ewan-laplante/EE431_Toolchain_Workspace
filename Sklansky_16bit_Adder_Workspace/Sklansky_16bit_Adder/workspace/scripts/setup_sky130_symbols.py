#!/usr/bin/env python3
"""Configure the local project Xschem path without overwriting existing settings."""
from pathlib import Path
import os,sys,re
root=Path(__file__).resolve().parent.parent
pdk=os.environ.get('PDK','sky130A')
paths=[]
if os.getenv('PDK_ROOT'):
    paths += [Path(os.environ['PDK_ROOT'])/pdk/'libs.tech/xschem',Path(os.environ['PDK_ROOT'])/'libs.tech/xschem']
paths += [Path(p)/pdk/'libs.tech/xschem' for p in ['/usr/local/share/pdk','/usr/share/pdk','/opt/pdk','/opt/pdks',str(Path.home()/'pdks'),'/home/ee431/pdks']]
found=next((p for p in paths if all((p/'sky130_fd_pr'/f).is_file() for f in ('nfet3_01v8.sym','pfet3_01v8.sym','nfet_01v8.sym','pfet_01v8.sym'))),None)
if not found:
    sys.exit('ERROR: SKY130 Xschem symbols missing. Set PDK_ROOT to the parent of sky130A or install PDK.')
rc=root/'xschemrc'
old=rc.read_text() if rc.exists() else ''
beg='# BEGIN SKLANSKY16_PATHS';end='# END SKLANSKY16_PATHS'
if beg in old and end in old:
    old=re.sub(re.escape(beg)+r'.*?'+re.escape(end)+r'\n?', '', old,flags=re.S)
use=[root,root/'sch',root/'devices',found]
use += [Path(x) for x in ['/usr/local/share/xschem/xschem_library','/usr/share/xschem/xschem_library'] if (Path(x)/'devices').is_dir()]
block='\n'+beg+'\n'+'if {![info exists XSCHEM_LIBRARY_PATH]} {set XSCHEM_LIBRARY_PATH {}}\n'
for p in use:
    block+=f'if {{[file isdirectory {{{p}}}]}} {{append XSCHEM_LIBRARY_PATH : [file normalize {{{p}}}]}}\n'
block+=end+'\n'
rc.write_text(old.rstrip()+'\n'+block)
print('SKY130 symbol library:',found)
print('Local Xschem configuration:',rc)
