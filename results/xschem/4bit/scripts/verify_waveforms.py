#!/usr/bin/env python3
"""Check 256 transient patterns in Xschem/ngspice wrdata output."""
import argparse, bisect, sys
from pathlib import Path

PINS = ['A0','B0','A1','B1','A2','B2','A3','B3','S0','S1','S2','S3','G3_0','P3_0']
STEP = 50e-9
VDD = 1.8
VTH = VDD/2


def load_table(path):
    data=[]
    for line_no,line in enumerate(path.read_text().splitlines(),1):
        s=line.strip()
        if not s or s.startswith(('#','*')): continue
        fields=s.split()
        try:
            vals=[float(x.replace('D','e').replace('d','e')) for x in fields]
        except ValueError:
            continue # includes wrdata's human-readable column header
        if len(vals) != 15:
            raise ValueError(f'line {line_no}: expected time + 14 voltage columns, got {len(vals)}')
        data.append(vals)
    if len(data)<256: raise ValueError(f'not enough numeric rows in {path}: {len(data)}')
    if not all(a[0]<b[0] for a,b in zip(data,data[1:])):
        raise ValueError('ngspice time values must be strictly increasing')
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('table', nargs='?', default='sklansky4_transient.dat')
    p.add_argument('--vdd',type=float,default=VDD)
    a=p.parse_args()
    data=load_table(Path(a.table))
    times=[v[0] for v in data]
    bad=[]
    analog=[]
    for i in range(256):
        t=(i+0.5)*STEP
        n=bisect.bisect_right(times,t)
        if n==0 or n==len(times): raise ValueError(f'sample {i} at {t:g}s is outside transient range')
        left,right=data[n-1],data[n]
        mix=(t-left[0])/(right[0]-left[0]); volts=[lv+(rv-lv)*mix for lv,rv in zip(left[1:],right[1:])]
        bits=[int(v>=a.vdd/2) for v in volts]
        vdict=dict(zip(PINS,bits))
        a4=sum(vdict[f'A{b}']<<b for b in range(4))
        b4=sum(vdict[f'B{b}']<<b for b in range(4))
        expected_a=i&15; expected_b=(i>>4)&15
        expected_sum=(expected_a+expected_b)&15
        expected_cout=(expected_a+expected_b)>>4
        expected_prop=int(((expected_a^expected_b)&15)==15)
        got_sum=sum(vdict[f'S{b}']<<b for b in range(4))
        got_cout=vdict['G3_0']; got_prop=vdict['P3_0']
        # Verify stimuli too; otherwise a test pattern could be missing.
        if (a4,b4,got_sum,got_cout,got_prop)!=(expected_a,expected_b,expected_sum,expected_cout,expected_prop):
            bad.append((i,expected_a,expected_b,a4,b4,expected_sum,got_sum,expected_cout,got_cout,expected_prop,got_prop))
        uncertain=[(pin,volt) for pin,volt in zip(PINS,volts) if 0.25*a.vdd<volt<0.75*a.vdd]
        if uncertain:
            analog.append((i,uncertain))
    if bad or analog:
        print(f'FAIL: {len(bad)} / 256 functional mismatches; {len(analog)} / 256 ambiguous-voltage samples')
        for i,ea,eb,aa,ab,es,gs,ec,gc,ep,gp in bad[:12]:
            print(f'  vector {i:3d}: driven A/B={aa:X}/{ab:X}, expected A/B={ea:X}/{eb:X}; '+
                  f'S={gs:X} expected {es:X}; Cout={gc} expected {ec}; P={gp} expected {ep}')
        for idx,uncertain in analog[:5]: print(f'  vector {idx:3d}: ambiguous: {uncertain}')
        return 1
    print('PASS: all 256 A/B input combinations; all four sums, carry-out G3_0, and P3_0')
    return 0

if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(2)
