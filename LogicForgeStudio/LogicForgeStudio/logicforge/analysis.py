"""Structural logic graph summary for the local browser analysis view."""
from collections import Counter

def overview(c):
    stages=Counter(g.depth for g in c.gates)
    fan=Counter(n for gate in c.gates for n in gate.inputs)
    sources=dict(c.inputs)
    prev={}
    for g in c.gates:
        hi=max(g.inputs,key=lambda n:c.net_depth.get(n,0))
        prev[g.output]=hi
    if c.outputs:
        end=max(c.outputs.values(),key=lambda n:c.net_depth.get(n,0))
        chain=[]
        for _ in range(len(c.gates)+2):
            chain.append(c.net_names.get(end,str(end)))
            if end not in prev:break
            end=prev[end]
        chain.reverse()
    else:chain=[]
    top=sorted(fan.items(),key=lambda pair:(-pair[1],str(c.net_names.get(pair[0]))))[:20]
    return {'gates':len(c.gates),'depth':max(stages,default=0),'outputs':len(c.outputs),
            'scopes':len(c.hierarchy['scopes']) if getattr(c,'hierarchy',None) else 1,
            'by_level':dict(stages),
            'hotspots':[{'net':c.net_names.get(n,f'n{n}'),'loads':count} for n,count in top],
            'longest_path':chain}
