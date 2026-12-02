#!/usr/bin/env python3
"""Import the user's actual Xschem simulation reference; produce a clean LVS-only copy.

Intentional and documented interface alignment:
  G3_0 -> Cout ; P3_0 remains a local circuit node, not a top-level pin.
No transistor, instance, or connection is otherwise changed.
"""
import argparse
import hashlib
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent

def build(source):
    data=source.read_text()
    lines=data.splitlines()
    defs=[];inside=False;body=[];name=None
    for raw in lines:
        t=raw.strip()
        if re.match(r'(?i)^\.subckt\s+',t):
            if inside:raise ValueError('Nested .subckt')
            inside=True;body=[raw];name=t.split()[1]
        elif inside:
            body.append(raw)
            if re.match(r'(?i)^\.ends\b',t):
                defs.append((name,body))
                inside=False;body=[];name=None
    if inside:raise ValueError('Unterminated .subckt in reference')
    expected={'Sklansky_4bit_custom_SKY130','AND','OR','XOR','NAND','Inverter','NOR'}
    names={n.lower() for n,_ in defs}
    if not {n.lower() for n in expected}<=names:
        raise ValueError('Reference missing circuit definitions: '+str(expected-names))
    output=['* LVS-only reference imported from '+source.name,
            '* The sole interface change is G3_0 -> Cout and removal of top port P3_0.',
            '* P3_0 stays an internal net. Original source remains unchanged.']
    matched=0
    for subckt,lines in defs:
        if subckt.lower()=='sklansky_4bit_custom_sky130':
            matched+=1
            h=lines[0].split();ports=h[2:]
            original='A0 B0 A1 B1 A2 B2 A3 B3 S0 S1 S2 S3 G3_0 P3_0 VDD GND'.lower().split()
            if [p.lower() for p in ports]!=original:
                raise ValueError('Unexpected original top-level ports: '+str(ports))
            ports=['Cout' if p=='G3_0' else p for p in ports if p!='P3_0']
            lines=['.subckt '+h[1]+' '+' '.join(ports)] + [
                re.sub(r'(?<![A-Za-z0-9_])G3_0(?![A-Za-z0-9_])','Cout',raw)
                if not raw.lstrip().startswith('*') else raw for raw in lines[1:]]
        output.extend(lines)
        output.append('')
    if matched!=1:raise ValueError('Expected exactly one full-adder definition')
    output.append('.end')
    dest=HERE/'reference/Sklansky4_reference_aligned.spice'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text('\n'.join(output)+'\n')
    record=HERE/'reference/SOURCE.txt'
    record.write_text('Source: '+str(source.resolve())+'\nSHA256: '+hashlib.sha256(source.read_bytes()).hexdigest()+'\n'
                      'Modification: G3_0 -> Cout; remove top-level P3_0 port only.\n')
    print('SOURCE copied into LVS-only circuit definitions: ',source)
    print('CREATED:',dest)
    return dest

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('reference',type=Path,help='Xschem-generated Sklansky_4bit_tb.spice')
    a=p.parse_args()
    try:build(a.reference.resolve())
    except Exception as err:print('ERROR:',err,file=sys.stderr);sys.exit(1)
