#!/usr/bin/env python3
"""Portable Xschem package structural check. Not an electrical simulation."""
from pathlib import Path
import re, csv, sys
p=Path(__file__).resolve().parent.parent/'sch'
orders={
 'AND':['A','B','VDD','Y','GND'],
 'OR':['A','B','Y','GND','VDD'],
 'XOR':['A','B','Y','GND','VDD'],
 'NAND':['A','Y','VDD','GND','B'],
 'NOR':['A','B','GND','VDD','Y'],
 'Inverter':['A','Y','VDD','GND'],
}
errors=[]
for cell,order in orders.items():
 symfile=p/f'{cell}.sym'; schfile=p/f'{cell}.sch'
 if not symfile.exists() or not schfile.exists():
  errors.append(f'{cell}: missing .sch/.sym'); continue
 sym=symfile.read_text(); sch=schfile.read_text()
 pins=re.findall(r'^B 5 .*?\{name=(\w+)',sym,re.M)
 ports=re.findall(r'^C \{devices/(?:ipin|opin|iopin)\.sym\} .*?\{name=\w+\s+lab=(\w+)',sch,re.M)
 if pins!=order: errors.append(f'{cell}: symbol pin order {pins} expected {order}')
 if set(ports)!=set(order) or len(ports)!=len(order): errors.append(f'{cell}: schematic ports {ports} expected {order}')
 if 'type=subcircuit' not in sym: errors.append(f'{cell}: subcircuit symbol type missing')
 for j,pin in enumerate(order,1):
  if not re.search(r'^B 5 [^\n]*\{name='+pin+r'\b[^\n]*\bspice_pin='+str(j)+r'\}',sym,re.M):
   errors.append(f'{cell}: bad spice_pin index for {pin} (expected {j})')
for schfile in p.glob('*.sch'):
 t=schfile.read_text()
 for path in re.findall(r'^C \{([^}]+\.sym)\}',t,re.M):
  if path.startswith(('devices/','sky130_fd_pr/')):continue
  if not (p/path).exists(): errors.append(f'{schfile.name} uses missing {path}')
 if '/home/ee431/' in t:errors.append(f'{schfile.name} contains external absolute path')
 if 'lab=xxx' in t:errors.append(f'{schfile.name} contains uncorrected xxx net label')
main=(p/'Sklansky_4bit_custom_SKY130.sch').read_text()
gates=re.findall(r'^C \{(AND|OR|XOR)\.sym\}',main,re.M)
if len(gates)!=22:errors.append(f'main adder contains {len(gates)} gate instances, expected 22')
expected_src=['AND','OR','XOR','NAND','NOR','Inverter']
for cell in expected_src:
 for ext in ('sch','sym'):
  if not (p.parent/'original_uploads'/f'{cell}.{ext}').exists():errors.append(f'original {cell}.{ext} missing')
if not list((p.parent/'original_uploads').glob('*.cv')):errors.append('original CircuitVerse source absent')
if errors:
 print('FAIL:\n'+'\n'.join(errors)); sys.exit(1)
print('PASS: 22 adder gates; six original custom-cell pairs with valid ports/pin order; 13 originals archived; all local schematic symbol dependencies found.')
print('NOTE: this does not validate ngspice, Xschem GUI, transistor behavior, or LVS.')
