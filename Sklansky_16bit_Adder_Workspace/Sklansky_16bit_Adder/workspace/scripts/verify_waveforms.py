#!/usr/bin/env python3
"""Check transistor-level ngspice wrdata waveforms against intended vector files."""
import argparse,bisect,csv,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
MODES={'quick':('quick_test_vectors.csv',False,160),'extension':('extension_test_vectors.csv',True,256),
       'stress':('stress_test_vectors.csv',False,1024),'extension-full':(None,True,131072)}
STEP=100e-9

def check(path,mode,vdd=1.8):
 vectfile,ext,count=MODES[mode]
 if vectfile:
  with (ROOT/'docs'/vectfile).open() as f:
   d=list(csv.DictReader(f));assert len(d)==count
   vectors=[(int(row['A_decimal']),int(row['B_decimal']))+((int(row['G7_0']),) if ext else ()) for row in d]
 else:vectors=None
 inames=[f'{t}{i}' for i in range(8,16) for t in 'AB']+['G7_0'] if ext else [f'{t}{i}' for i in range(16) for t in 'AB']
 onames=[f'S{i}' for i in range(8,16)]+['Cout'] if ext else [f'S{i}' for i in range(16)]+['Cout']
 cols=len(inames)+len(onames)
 records=[]
 with path.open() as f:
  for ln,row in enumerate(f,1):
   if not row.strip():continue
   try:z=[float(t.replace('D','e').replace('d','e')) for t in row.split()]
   except ValueError:continue
   if len(z)!=cols+1:raise ValueError(f'row {ln}: expected {cols+1} columns, got {len(z)}')
   records.append(z)
 if not records:raise ValueError('empty waveform')
 times=[r[0] for r in records]
 if any(a>=b for a,b in zip(times,times[1:])):raise ValueError('waveform times are not increasing')
 for i in range(count):
  when=(i+.5)*STEP;j=bisect.bisect_right(times,when)
  if j<1 or j>=len(times):raise ValueError(f'vector {i} missing at t={when}s; file ends at {times[-1]}s')
  lo,hi=records[j-1],records[j];alpha=(when-lo[0])/(hi[0]-lo[0])
  vs=[a+alpha*(b-a) for a,b in zip(lo[1:],hi[1:])]
  ambiguous=[k for k,v in zip(inames+onames,vs) if vdd*.25<v<vdd*.75]
  if ambiguous:raise AssertionError(f'vector {i} intermediate voltage on {ambiguous[:6]}')
  pins={n:int(v>=vdd/2) for n,v in zip(inames+onames,vs)}
  if ext:
   expa,expb,expc=(i&255,(i>>8)&255,(i>>16)&1) if vectors is None else vectors[i]
   ina=sum(pins[f'A{k}']<<(k-8) for k in range(8,16))
   inb=sum(pins[f'B{k}']<<(k-8) for k in range(8,16));inc=pins['G7_0']
   outs=sum(pins[f'S{k}']<<(k-8) for k in range(8,16));carry=pins['Cout'];x=expa+expb+expc
   got=(ina,inb,inc,outs,carry);wanted=(expa,expb,expc,x&255,x>>8)
  else:
   expa,expb=vectors[i]
   ina=sum(pins[f'A{k}']<<k for k in range(16));inb=sum(pins[f'B{k}']<<k for k in range(16))
   outs=sum(pins[f'S{k}']<<k for k in range(16));carry=pins['Cout'];x=expa+expb
   got=(ina,inb,outs,carry);wanted=(expa,expb,x&65535,x>>16)
  if got!=wanted:raise AssertionError(f'vector {i}: actual {got} expected {wanted}')
 print(f'PASS: {count} {mode} transistor-level waveform vectors, sums and Cout')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('path',type=Path);p.add_argument('--mode',choices=MODES,required=True);p.add_argument('--vdd',type=float,default=1.8)
 a=p.parse_args();check(a.path,a.mode,a.vdd)
