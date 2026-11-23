#!/usr/bin/env python3
"""Recheck actual corrected CircuitVerse gate netlist for all 131072 upper input cases."""
import json, itertools, re, collections
from pathlib import Path
cv=next((Path(__file__).resolve().parent.parent/'original_uploads').glob('16_bit*6_17_49_PM.cv'))
s=json.loads(cv.read_text())['scopes'][0];nodes=s['allNodes'];parent=list(range(len(nodes)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
for i,n in enumerate(nodes):
 for j in n['connections']:
  a,b=find(i),find(j)
  if a!=b:parent[b]=a
inputs={find(n['customData']['nodes']['output1']):re.sub(r'\W+','_',n['label'].replace(' ','').strip()).strip('_') for n in s['Input']}
assert set(inputs.values())=={f'{t}{i}' for i in range(8,16) for t in 'AB'}|{'G7_0'}
g=[]
for typ in ['AndGate','OrGate','XorGate']:
 for n in s[typ]:
  a=n['customData']['nodes'];g.append((typ,re.sub(r'\W+','_',n['label'].replace(' ','').strip()).strip('_'),find(a['output1']),tuple(find(i) for i in a['inp'])))
assert len(g)==75
outs={}
for x in s['Output']:
 net=find(x['customData']['nodes']['inp1'])
 dr=[q for q in g if q[2]==net];assert len(dr)==1
 name=dr[0][1] if dr[0][0]=='XorGate' else 'Cout'
 assert name not in outs;outs[name]=net
assert set(outs)=={f'S{i}' for i in range(8,16)}|{'Cout'}
probe={nm:net for typ,nm,net,ins in g if nm in ('G15_8','P15_8')}
assert len(probe)==2
known=set(inputs);topo=[];remaining=g[:]
while remaining:
 ready=[gate for gate in remaining if all(n in known for n in gate[3])]
 assert ready, 'missing driver or combinational loop'
 for gate in ready:known.add(gate[2]);topo.append(gate);remaining.remove(gate)
op={'AndGate':lambda a,b:a&b,'OrGate':lambda a,b:a|b,'XorGate':lambda a,b:a^b}
for a,b,c in itertools.product(range(256),range(256),range(2)):
 v={net:((a if nm[0]=='A' else b)>>(int(nm[1:])-8))&1 if nm[0] in 'AB' else c for net,nm in inputs.items()}
 for typ,nm,out,ins in topo:v[out]=op[typ](v[ins[0]],v[ins[1]])
 sm=sum(v[outs[f'S{i}']]<<(i-8) for i in range(8,16))
 exp=a+b+c
 assert (sm,v[outs['Cout']])==(exp&255,exp>>8),(a,b,c)
 assert v[probe['G15_8']]==int(a+b>=256)
 assert v[probe['P15_8']]==int((a^b)==255)
print('PASS: corrected CV - all 131072 extension combinations, sums, Cout, G15_8, P15_8')
