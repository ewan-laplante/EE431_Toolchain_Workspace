#!/usr/bin/env python3
"""Set all generated testbenches to an installed SKY130 TT SPICE model path."""
from pathlib import Path
import os,sys,re
root=Path(__file__).resolve().parent.parent
pdk=os.environ.get('PDK','sky130A')
paths=[]
if len(sys.argv)==2:paths.append(Path(sys.argv[1]))
if os.getenv('SKY130_MODEL_LIB'):paths.append(Path(os.environ['SKY130_MODEL_LIB']))
if os.getenv('PDK_ROOT'):paths.append(Path(os.environ['PDK_ROOT'])/pdk/'libs.tech/ngspice/sky130.lib.spice')
paths += [Path(x)/pdk/'libs.tech/ngspice/sky130.lib.spice' for x in ['/usr/local/share/pdk','/usr/share/pdk','/opt/pdk']]
found=next((p.resolve() for p in paths if p.is_file()),None)
if not found:sys.exit('ERROR: SKY130 models not found. Supply path to sky130.lib.spice as an argument.')
for name in ['Sklansky_16bit_tb_quick.sch', 'Sklansky_16bit_extension_tb.sch', 'Sklansky_16bit_tb_stress.sch', 'Sklansky_16bit_extension_tb_exhaustive.sch']:
    p=root/'sch'/name;t=p.read_text()
    new,n=re.subn(r'(?m)^\.lib [^\n]+ tt$',f'.lib {found} tt',t,count=1)
    if n!=1:sys.exit(f'Cannot find a .lib tt line in {p}')
    p.write_text(new)
print('Using SKY130 TT models:',found)
