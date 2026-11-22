#!/usr/bin/env python3
"""Check ngspice wrdata output for extension (1024), quick or full 8-bit tests."""
import argparse, bisect, csv, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
STEP=100e-9

def load(path,cols):
    rows=[]
    with path.open() as f:
        for lineno,line in enumerate(f,1):
            try:v=[float(x.replace('D','e').replace('d','e')) for x in line.split()]
            except ValueError:continue
            if len(v)!=cols+1:raise ValueError(f'line {lineno}: expected {cols+1} fields, got {len(v)}')
            rows.append(v)
    if not rows:raise ValueError('no waveform data')
    if any(a[0]>=b[0] for a,b in zip(rows,rows[1:])):raise ValueError('time must be increasing')
    return rows

def verify(path,mode,vdd):
    if mode=='extension':
        inputs=[f'{j}{k}' for k in range(4,8) for j in 'AB']+['G3_0','P3_0']
        outputs=[f'S{k}' for k in range(4,8)]+['G7_0','P7_0']
        expected_count=1024
    else:
        inputs=[f'{j}{k}' for k in range(8) for j in 'AB']
        outputs=[f'S{k}' for k in range(8)]+['G7_0','P7_0']
        cases=[]
        if mode=='quick':
            with (ROOT/'docs/quick_test_vectors.csv').open() as f:
                cases=[(int(r['A_decimal']),int(r['B_decimal'])) for r in csv.DictReader(f)]
        expected_count=65536 if mode=='full' else len(cases)
    names=inputs+outputs
    rows=load(path,len(names));times=[r[0] for r in rows]
    bad=[]; uncertain=[]
    for k in range(expected_count):
        t=(k+.5)*STEP
        j=bisect.bisect_right(times,t)
        if j==0 or j==len(times):raise ValueError(f'sample {k} at {t:g}s missing (file ends at {times[-1]:g}s)')
        low,high=rows[j-1],rows[j]
        mix=(t-low[0])/(high[0]-low[0])
        volts=[a+(b-a)*mix for a,b in zip(low[1:],high[1:])]
        pins={n:int(v>=vdd/2) for n,v in zip(names,volts)}
        uncertain_pins=[n for n,v in zip(names,volts) if .25*vdd<v<.75*vdd]
        if uncertain_pins:uncertain.append((k,uncertain_pins))
        if mode=='extension':
            hi_a=sum(pins[f'A{i}']<<(i-4) for i in range(4,8))
            hi_b=sum(pins[f'B{i}']<<(i-4) for i in range(4,8))
            expected_ha=(k>>0)&15;expected_hb=(k>>4)&15
            exp_g=(k>>8)&1;exp_p=(k>>9)&1
            sm=expected_ha+expected_hb+exp_g
            exp_s=sm&15;exp_c=sm>>4;exp_prop=int(expected_ha^expected_hb==15 and exp_p)
            got_s=sum(pins[f'S{i}']<<(i-4) for i in range(4,8))
            result=((hi_a,hi_b,pins['G3_0'],pins['P3_0'],got_s,pins['G7_0'],pins['P7_0']),
                    (expected_ha,expected_hb,exp_g,exp_p,exp_s,exp_c,exp_prop))
        else:
            a=sum(pins[f'A{i}']<<i for i in range(8))
            b=sum(pins[f'B{i}']<<i for i in range(8))
            ea,eb=cases[k] if mode=='quick' else (k&255,(k>>8)&255)
            result=((a,b,sum(pins[f'S{i}']<<i for i in range(8)),pins['G7_0'],pins['P7_0']),
                    (ea,eb,(ea+eb)&255,(ea+eb)>>8,int((ea^eb)==255)))
        if result[0]!=result[1]:bad.append((k,result))
    if bad or uncertain:
        print(f'FAIL: {len(bad)} incorrect results, {len(uncertain)} ambiguous samples / {expected_count} vectors')
        for k,(got,want) in bad[:10]:print(f'  vector {k}: got {got} expected {want}')
        for k,pins in uncertain[:5]:print(f'  ambiguous voltage at vector {k}: {pins}')
        return 1
    print(f'PASS: {expected_count} {mode} transistor-level vectors; all inputs, sums, carry-out and group propagate')
    return 0

def main():
    p=argparse.ArgumentParser();p.add_argument('waveform');p.add_argument('--mode',choices=['quick','full','extension'],required=True);p.add_argument('--vdd',type=float,default=1.8)
    a=p.parse_args();return verify(Path(a.waveform),a.mode,a.vdd)
if __name__=='__main__':
    try:sys.exit(main())
    except (OSError,ValueError) as e:sys.exit(f'ERROR: {e}')
