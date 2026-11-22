#!/usr/bin/env python3
"""Locate SKY130 Xschem PR symbols and add the PDK library to local xschemrc.
Does not alter or replace user gate designs or external PDK files.
"""
from pathlib import Path
import os, sys, re
here=Path(__file__).resolve().parent.parent
pdk=os.getenv('PDK','sky130A')
base=os.getenv('PDK_ROOT','')
options=[]
if base: options.extend([Path(base)/pdk/'libs.tech/xschem',Path(base)/'libs.tech/xschem'])
for path in ['/usr/local/share/pdk','/usr/share/pdk','/opt/pdk','/opt/pdks',str(Path.home()/'pdks'),'/home/ee431/pdks']:
    options.append(Path(path)/pdk/'libs.tech/xschem')
required=['nfet3_01v8.sym','pfet3_01v8.sym','nfet_01v8.sym','pfet_01v8.sym']
options=list(dict.fromkeys(str(o.resolve()) for o in options))
found=None
for option in options:
    d=Path(option)/'sky130_fd_pr'
    if all((d/f).is_file() for f in required):
        found=Path(option)
        break
if not found:
    print('ERROR: Cannot locate the four SKY130 transistor Xschem symbols.', file=sys.stderr)
    print('  Your ngspice model library was found, but Xschem also requires .sym files.',file=sys.stderr)
    print('  Look for the symbols with:',file=sys.stderr)
    print("  find /usr /opt /home -type f -path '*/sky130_fd_pr/nfet3_01v8.sym' 2>/dev/null",file=sys.stderr)
    print('  If they exist elsewhere, set PDK_ROOT to the directory above sky130A, then rerun.',file=sys.stderr)
    print('  Or add that directory to XSCHEM_LIBRARY_PATH in your xschemrc.',file=sys.stderr)
    sys.exit(2)
print('Using SKY130 Xschem symbols:',found/'sky130_fd_pr')
rc=here/'xschemrc'
old=rc.read_text() if rc.exists() else ''
beg='# BEGIN SKLANSKY_AUTO_SKY130_PATH'
end='# END SKLANSKY_AUTO_SKY130_PATH'
if beg in old and end in old:
    old=re.sub(re.escape(beg)+r'.*?'+re.escape(end)+r'\n?', '', old,flags=re.DOTALL)
# Tcl braces around literal paths avoid escaping syntax; use ':' separated Xschem paths.
paths=[str(here),str(here/'sch'),str(here/'devices'),str(found)]
for std in ['/usr/local/share/xschem/xschem_library','/usr/share/xschem/xschem_library']:
    if (Path(std)/'devices').is_dir(): paths.append(std)
block='\n'+beg+'\n'+'if {![info exists XSCHEM_LIBRARY_PATH]} {set XSCHEM_LIBRARY_PATH {}}\n'
for path in paths:
    block += f'if {{[file isdirectory {{{path}}}]}} {{append XSCHEM_LIBRARY_PATH : [file normalize {{{path}}}]}}\n'
block+=end+'\n'
rc.write_text(old.rstrip()+'\n'+block)
print('Updated local xschemrc (preserved pre-existing settings):',rc)
