#!/usr/bin/env python3
"""Check local schematic references, symbol pins, hierarchy and independent TB sources."""
import re,sys,collections
from pathlib import Path
root=Path(__file__).resolve().parent.parent;sch=root/'sch';bad=[]
names=['AND','OR','XOR','NAND','NOR','Inverter','Sklansky_4bit_custom_SKY130',
'Sklansky_8bit_extension_custom_SKY130','Sklansky_8bit_custom_SKY130',
'Sklansky_16bit_extension_custom_SKY130','Sklansky_16bit_custom_SKY130']
for name in names:
 for ext in ['sch','sym']:
  if not (sch/f'{name}.{ext}').exists():bad.append(f'missing: {name}.{ext}')
for f in sch.glob('*.sch'):
 txt=f.read_text()
 for sym in re.findall(r'^C \{([^}]+\.sym)\}',txt,re.M):
  if sym.startswith('sky130_fd_pr/'):continue
  if not (root/sym if sym.startswith('devices/') else sch/sym).exists():bad.append(f'{f.name} cannot resolve {sym}')
for name,ninputs,noutputs in [('Sklansky_16bit_extension_custom_SKY130',17,9),('Sklansky_16bit_custom_SKY130',32,17)]:
 sym=(sch/f'{name}.sym').read_text();ts=(sch/f'{name}.sch').read_text()
 sp=re.findall(r'^B 5 .*?\{name=([^ ]+)',sym,re.M)
 ports=re.findall(r'^C \{devices/(?:ipin|opin|iopin)\.sym\} .*?\{name=[^ ]+ lab=([^ }]+)',ts,re.M)
 if len(sp)!=ninputs+noutputs+2 or len(sp)!=len(set(sp)):bad.append(f'{name}: symbol pin count or names incorrect')
 if set(sp)!=set(ports):bad.append(f'{name}: schematic and symbol pins do not match')
 if len(ports)!=len(set(ports)):bad.append(f'{name}: duplicate external ports')
t=(sch/'Sklansky_16bit_extension_custom_SKY130.sch').read_text()
for typ,n in [('AND',39),('OR',20),('XOR',16)]:
 if len(re.findall(rf'^C \{{{typ}\.sym\}}',t,re.M))!=n:bad.append(f'{typ}: incorrect gate count')
for mode,n in [('quick',32),('stress',32),('extension',17),('extension_exhaustive',17)]:
 name='Sklansky_16bit_extension_tb'+('' if mode=='extension' else '_exhaustive') if mode.startswith('extension') else f'Sklansky_16bit_tb_{mode}'
 tb=(sch/f'{name}.sch').read_text()
 src=re.findall(r'^C \{TB_VSOURCE\.sym\} (-?\d+) (-?\d+) 0 0 \{name=([^ ]+)',tb,re.M)
 if len(src)!=n+1:bad.append(f'{name}: expected {n+1} sources, found {len(src)}')
 pts=[(int(x),int(y)) for x,y,z in src]
 if len(pts)!=len(set(pts)):bad.append(f'{name}: overlapped voltage sources')
 for x,y,z in src:
  if f'N {x} {int(y)+55} {x} {int(y)+115} {{lab=0}}' not in tb:bad.append(f'{name}: {z} missing independent ground lead')
if bad:print('FAIL');print('\n'.join(bad));sys.exit(1)
print('PASS: 75 CV gates, complete hierarchy, 11 schematic/symbol pairs, 4 independent-source testbenches')
