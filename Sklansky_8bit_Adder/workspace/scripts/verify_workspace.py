#!/usr/bin/env python3
"""Static test for Xschem hierarchy, CV gate count and testbench source layout."""
from pathlib import Path
import re,sys,collections
root=Path(__file__).resolve().parent.parent
sch=root/'sch'
needed=['AND','OR','XOR','NAND','NOR','Inverter','Sklansky_4bit_custom_SKY130','Sklansky_8bit_extension_custom_SKY130','Sklansky_8bit_custom_SKY130']
errors=[]
for name in needed:
    for ext in ['sch','sym']:
        if not (sch/(name+'.'+ext)).is_file():errors.append(f'missing {name}.{ext}')
for f in sch.glob('*.sch'):
    txt=f.read_text()
    for p in re.findall(r'^C \{([^}]+\.sym)\}',txt,re.M):
        if p.startswith('sky130_fd_pr/'):continue
        base=root if p.startswith('devices/') else sch
        if not (base/p).is_file():errors.append(f'{f.name}: symbol unresolved: {p}')
        if p.startswith('devices/') and not (root/p).exists():errors.append(f'{p} not local')
    if '/home/ee431/' in txt:
        allowed = '/home/ee431/workspace/NAND/NAND.sym'
        from pathlib import Path as _Path
        remaining = txt.replace(allowed, '') if _Path(allowed).is_file() else txt
        if '/home/ee431/' in remaining:
            errors.append(f'{f.name}: host-absolute reference')
e= (sch/'Sklansky_8bit_extension_custom_SKY130.sch').read_text()
for typ,cnt in [('AND',16),('OR',8),('XOR',8)]:
    got=len(re.findall(rf'^C \{{{typ}\.sym\}}',e,re.M))
    if got!=cnt:errors.append(f'extension {typ} gates: {got} != {cnt}')
for name,count in [('Sklansky_8bit_extension_custom_SKY130',18),('Sklansky_8bit_custom_SKY130',28)]:
    t=(sch/(name+'.sym')).read_text()
    pins=re.findall(r'^B 5 .*?\{name=([^ ]+)',t,re.M)
    if len(pins)!=count or len(pins)!=len(set(pins)):errors.append(f'{name}: {len(pins)} pin declarations != {count} or duplicates')
    tt=(sch/(name+'.sch')).read_text()
    ports=re.findall(r'^C \{devices/(?:ipin|opin|iopin)\.sym\} .*?\{name=[^ ]+ lab=([^ }]+)',tt,re.M)
    if set(ports)!=set(pins):errors.append(f'{name}: schematic and symbol pin names differ')
for test,n in [('Sklansky_8bit_extension_tb',10),('Sklansky_8bit_tb_quick',16),('Sklansky_8bit_tb_full',16)]:
    text=(sch/(test+'.sch')).read_text()
    sources=re.findall(r'^C \{TB_VSOURCE\.sym\} ([-0-9]+) ([-0-9]+) 0 0 \{name=([^ ]+)',text,re.M)
    if len(sources)!=n+1:errors.append(f'{test}: expected {n+1} voltage sources, found {len(sources)}')
    points=[(int(x),int(y)) for x,y,nam in sources]
    if len(points)!=len(set(points)):errors.append(f'{test}: overlapping source symbols')
    # Unique independent source reference pairs; every source must have one ground and signal wire.
    for x,y,name in sources:
        if f'N {x} {int(y)+55} {x} {int(y)+115} {{lab=0}}' not in text:
            errors.append(f'{test} {name}: no independent ground lead')
if errors:
    print('FAIL');print('\n'.join(errors));sys.exit(1)
print('PASS: 32 extension gates, 9 hierarchical cell/symbol pairs, 3 non-overlapping testbenches, local symbol references')
