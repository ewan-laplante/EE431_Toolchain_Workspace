#!/usr/bin/env python3
"""Exhaustively recheck the original CircuitVerse extension against arithmetic.
This also checks 65536 full-adder combinations, via the known lower-four-bit equations.
No installed PDK, xschem or ngspice is required.
"""
from pathlib import Path
import json, itertools, collections
cv=next((Path(__file__).resolve().parent.parent/'original_uploads').glob('8_bit*.cv'))
s=json.loads(cv.read_text())['scopes'][0]
nodes=s['allNodes']; parent=list(range(len(nodes)))
def find(i):
    while parent[i]!=i: parent[i]=parent[parent[i]];i=parent[i]
    return i
for i,node in enumerate(nodes):
    for j in node['connections']:
        a,b=find(i),find(j)
        if a!=b:parent[b]=a
inputs={find(e['customData']['nodes']['output1']):e['label'].replace(' ','').replace(':','_') for e in s['Input']}
G=[]
for typ in ['AndGate','OrGate','XorGate']:
    for o in s[typ]:
        n=o['customData']['nodes']
        G.append((typ,o['label'].replace(' ','').replace(':','_'),find(n['output1']),[find(p) for p in n['inp']]))
outputs={}
for o in s['Output']:
    n=find(o['customData']['nodes']['inp1']);m=[name for typ,name,net,_ in G if net==n]
    assert len(m)==1
    outputs[m[0]]=n
assert set(outputs)=={'G7_0','P7_0','S4','S5','S6','S7'}
assert len(G)==32
op={'AndGate':lambda a,b:a&b,'OrGate':lambda a,b:a|b,'XorGate':lambda a,b:a^b}

def solve(hi_a,hi_b,g30,p30):
    p={f'A{i}':(hi_a>>(i-4))&1 for i in range(4,8)}
    p.update({f'B{i}':(hi_b>>(i-4))&1 for i in range(4,8)})
    p['G3_0']=g30;p['P3_0']=p30
    v={n:p[nm] for n,nm in inputs.items()}
    for _ in range(32):
        changes=0
        for typ,label,out,ins in G:
            if out not in v and all(q in v for q in ins):v[out]=op[typ](*(v[x] for x in ins));changes+=1
        if not changes:break
    assert len(v)==len(inputs)+len(G)
    return {name:v[n] for name,n in outputs.items()}

for a,b,g,p in itertools.product(range(16),range(16),range(2),range(2)):
    out=solve(a,b,g,p)
    sm=a+b+g
    assert sum(out[f'S{i}']<<(i-4) for i in range(4,8))==sm&15,(a,b,g,p)
    assert out['G7_0']==sm>>4
    assert out['P7_0']==int((a^b)==15 and p)
print('PASS: 1024 independent 8-bit extension input combinations')
for a,b in itertools.product(range(256),repeat=2):
    v=(a&15)+(b&15)
    r=solve(a>>4,b>>4,v>>4,int(((a^b)&15)==15))
    sums=(v&15)+sum(r[f'S{i}']<<i for i in range(4,8))
    assert sums==(a+b)&255
    assert r['G7_0']==(a+b)>>8
    assert r['P7_0']==int((a^b)==255)
print('PASS: 65536 full 8-bit logical combinations (CV extension + verified 4-bit equations)')
