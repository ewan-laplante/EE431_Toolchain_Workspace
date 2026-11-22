#!/usr/bin/env python3
"""Find SKY130 model library and update the testbench .lib command."""
import os, sys, re
from pathlib import Path

SCH=Path(__file__).resolve().parent.parent/'sch'/'Sklansky_4bit_tb.sch'
CANDIDATES=[
    Path(os.getenv('SKY130_MODEL_LIB','')) if os.getenv('SKY130_MODEL_LIB') else None,
    (Path(os.getenv('PDK_ROOT',''))/'sky130A/libs.tech/ngspice/sky130.lib.spice') if os.getenv('PDK_ROOT') else None,
    Path('/usr/local/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice'),
    Path('/usr/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice'),
    Path('/opt/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice'),
]
if len(sys.argv)==2: CANDIDATES.insert(0,Path(sys.argv[1]))
model=next((p.resolve() for p in CANDIDATES if p and p.is_file()),None)
if model is None:
    print('ERROR: SKY130 TT model library not found. Pass the path as an argument:',file=sys.stderr)
    print('  python3 configure_models.py /absolute/path/to/sky130.lib.spice',file=sys.stderr)
    print("Locate it with: find /usr /opt /root -name sky130.lib.spice 2>/dev/null",file=sys.stderr)
    sys.exit(1)
text=SCH.read_text()
new,n=re.subn(r'(?m)^\.lib \S+ tt$',f'.lib {model} tt',text,count=1)
if n != 1:
    print('ERROR: Cannot find testbench TT .lib line.',file=sys.stderr);sys.exit(1)
SCH.write_text(new)
print(f'Using SKY130 TT models: {model}')
