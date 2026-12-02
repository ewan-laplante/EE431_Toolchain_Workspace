#!/usr/bin/env python3
from pathlib import Path
import re
root=Path(__file__).resolve().parent.parent/'sch'
sch=(root/'Sklansky_4bit_custom_SKY130.sch').read_text()
sym=(root/'Sklansky_4bit_custom_SKY130.sym').read_text()
tb=(root/'Sklansky_4bit_tb.sch').read_text()
ports=[f'{c}{i}' for i in range(4) for c in 'AB'] + ['S0','S1','S2','S3','G3_0','P3_0','VDD','GND']
for k,p in enumerate(ports,1):
    assert re.search(r'\{name='+p+r' dir=\w+ spice_pin='+str(k)+r'\}',sym),p
    assert re.search(r'C \{devices/(?:ipin|opin|iopin)\.sym\}[^\n]+lab='+p+r'\}',sch),p
for p in ports:
    assert p in tb,p
for p in [f'{x}{i}' for i in range(4) for x in 'AB']:
    assert re.search(r'C \{TB_VSOURCE\.sym\}[^\n]+name=V'+p+r' ',tb),p
assert tb.count('C {TB_VSOURCE.sym}')==9
assert tb.count('C {Sklansky_4bit_custom_SKY130.sym}')==1
for p in ['AND','OR','XOR','NAND','NOR','Inverter']:
    assert (root/(p+'.sch')).exists()
    assert (root/(p+'.sym')).exists()
# Check no input pulser's upper terminal overlaps the preceding source ground rail.
for x in (270,690):
    for cy in (405,640,875):
        assert f'N {x} {cy-55} {x} {cy-95} ' in tb, (x,cy)
        assert f'N {x} {cy-55} {x} {cy-130} ' not in tb, (x,cy)
# Duplicate transistor positions are not permitted in the working XOR schematic.
xor=(root/'XOR.sch').read_text()
assert len(re.findall(r'C \{sky130_fd_pr/nfet3_01v8\.sym\} -100 60 0 0 \{',xor))==1
print('PASS: hierarchical pins, 8 independent stimulus sources, supply, no duplicate XOR M6, custom hierarchy.')
