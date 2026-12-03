"""Exact combinational equivalence of two gate DAGs using reduced ordered BDDs.

Proof applies to ideal Boolean gate functions, *not* the transistors or SPICE
library mapping. Controlled memory use: large hard cases report inconclusive.
"""
from __future__ import annotations
from .circuit import CircuitError

class LimitExceeded(Exception): pass

class BDD:
    def __init__(self, inputs, limit=300000):
        import re
        self.inputs=sorted(inputs,key=lambda x:(int(re.search(r'(\d+)$',x).group(1)) if re.search(r'(\d+)$',x) else 100000,x));self.limit=limit
        self.nodes=[None,None];self.unique={};self.cache={}
        self.vars={name:self.mk(i,0,1) for i,name in enumerate(self.inputs)}
    def mk(self, var, lo, hi):
        if lo==hi:return lo
        key=(var,lo,hi)
        if key not in self.unique:
            if len(self.nodes)>=self.limit:raise LimitExceeded('BDD node limit reached')
            self.unique[key]=len(self.nodes);self.nodes.append(key)
        return self.unique[key]
    def neg(self,x):return self.op('xor',x,1)
    def op(self,op,a,b):
        key=(op,a,b)
        if key in self.cache:return self.cache[key]
        if a<2 and b<2:
            v={'and':a&b,'or':a|b,'xor':a^b}[op]
        else:
            av=self.nodes[a][0] if a>=2 else len(self.inputs)
            bv=self.nodes[b][0] if b>=2 else len(self.inputs)
            var=min(av,bv)
            alo,ahi=(self.nodes[a][1:] if av==var else (a,a))
            blo,bhi=(self.nodes[b][1:] if bv==var else (b,b))
            v=self.mk(var,self.op(op,alo,blo),self.op(op,ahi,bhi))
        self.cache[key]=v
        return v
    def gate(self,kind,values):
        if kind in ('Buffer','BUF'):return values[0]
        if kind=='NotGate':return self.neg(values[0])
        base={'AndGate':'and','OrGate':'or','XorGate':'xor','NandGate':'and','NorGate':'or','XnorGate':'xor'}.get(kind)
        if not base:raise CircuitError(f'Proof does not recognize {kind}')
        v=values[0]
        for x in values[1:]:v=self.op(base,v,x)
        return self.neg(v) if kind in ('NandGate','NorGate','XnorGate') else v


def prove_parts(circuit, parts, aliases=None, max_nodes=300000):
    """CircuitVerse vs expanded Xschem gate-level netlist; exact if status=PASS.
    Returns metadata and counterexample only if mismatch was proven (not currently
    extracted); never calls random testing a proof.
    """
    b=BDD(circuit.input_pins,max_nodes)
    try:
        first={n:b.vars[name] for n,name in circuit.inputs.items()}
        src=dict(first)
        for gate in circuit.gates:
            src[gate.output]=b.gate(gate.kind,[src[i] for i in gate.inputs])
        dst=dict(first)
        for kind,ins,out in parts:
            if any(i not in dst for i in ins):raise CircuitError('Export has undriven gate input')
            dst[out]=b.gate(kind,[dst[i] for i in ins])
        aliases=aliases or {}
        failed=[]
        for name,n in circuit.outputs.items():
            target=aliases.get(n,n)
            if target not in dst or src[n]!=dst[target]:failed.append(name)
        return {'status':'FAIL' if failed else 'PASS','method':'reduced ordered BDD','scope':'ideal Boolean gate-level connectivity, not transistor-level cells','bdd_nodes':len(b.nodes),'outputs_checked':len(circuit.outputs),'mismatched_outputs':failed}
    except (LimitExceeded,RecursionError):
        return {'status':'INCONCLUSIVE','method':'reduced ordered BDD','scope':'ideal gate-level connectivity','bdd_nodes':len(b.nodes),'reason':'Symbolic node or recursion limit reached; do not treat sampling as formal proof'}


def prove_exported_schematic(circuit, schematic, mapped_parts, gate_symbols, pinmaps, max_nodes=300000):
    """Prove the *serialized flat Xschem view* against CircuitVerse.

    Read gate placements and each labelled pin stub from the .sch file, then
    rebuild the ideal Boolean network. A misplaced/relabelled wire fails.
    Cell transistor behavior is deliberately outside this proof's scope.
    """
    import re
    from pathlib import Path
    raw=Path(schematic).read_text()
    match_gate=re.compile(r'^C \{([^}]+\.sym)\} ([-\d.]+) ([-\d.]+) 0 0 \{name=xg(\d+)\}',re.M)
    match_wire=re.compile(r'^N ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+) \{lab=([^} ]+)\}',re.M)
    wires={}
    for m in match_wire.finditer(raw):
        a=(round(float(m.group(1))),round(float(m.group(2))))
        b=(round(float(m.group(3))),round(float(m.group(4))))
        for key in (a,b):
            if key in wires and wires[key]!=m.group(5):
                # One geometric vertex may carry several rails in a malformed
                # schematic. Flag it instead of silently selecting a wire.
                raise CircuitError(f'Conflicting Xschem wire labels at {key}')
            wires[key]=m.group(5)
    exported=[]
    for m in match_gate.finditer(raw):
        stem=Path(m.group(1)).stem
        idx=int(m.group(4))-1
        if idx>=len(mapped_parts):raise CircuitError('Unexpected gate in Xschem schematic')
        kind, _, _=mapped_parts[idx]
        expected=gate_symbols[kind]
        if stem!=expected:raise CircuitError(f'Wrong symbol for generated gate {idx+1}: {stem} instead of {expected}')
        coords=pinmaps[stem]['coords'];spec=pinmaps[stem]['spec']
        center=(round(float(m.group(2))),round(float(m.group(3))))
        def net(pin):
            if pin not in coords:raise CircuitError(f'Symbol {stem} has no pin {pin}')
            off=coords[pin]
            actual=(center[0]+off[0],center[1]+off[1])
            if actual not in wires:raise CircuitError(f'Missing labelled wire at {stem}.{pin} {actual}')
            return wires[actual]
        ins=[net(pin) for pin in spec['inputs'][:len(mapped_parts[idx][1])]]
        out=net(spec['output'])
        exported.append((idx,kind,ins,out))
    if len(exported)!=len(mapped_parts):
        raise CircuitError(f'Only {len(exported)} of {len(mapped_parts)} gate instances found in exported schematic')
    if len(set(x[0] for x in exported))!=len(mapped_parts):
        raise CircuitError('Duplicated gate instance names in Xschem schematic')
    nodes=BDD(circuit.input_pins,max_nodes)
    src={n:nodes.vars[name] for n,name in circuit.inputs.items()}
    try:
        for g in circuit.gates:
            src[g.output]=nodes.gate(g.kind,[src[n] for n in g.inputs])
        dst=dict(nodes.vars)
        remaining=list(exported)
        while remaining:
            ready=[p for p in remaining if all(n in dst for n in p[2])]
            if not ready:
                raise CircuitError('Exported Xschem has an undriven input or cycle: '+repr(remaining[:3]))
            for idx,kind,ins,out in ready:
                if out in dst:raise CircuitError(f'Double driver in exported Xschem: {out}')
                dst[out]=nodes.gate(kind,[dst[n] for n in ins]);remaining.remove((idx,kind,ins,out))
        mismatched=[]
        for name,original in circuit.outputs.items():
            # Output names are the net names used by generated opin symbols.
            if name not in dst or dst[name]!=src[original]:mismatched.append(name)
        return {'status':'FAIL' if mismatched else 'PASS','method':'reduced ordered BDD after parsing generated Xschem wire stubs',
                'scope':'serialized flat Xschem labelled nets, ideal Boolean cell behavior only',
                'outputs_checked':len(circuit.outputs),'instances_checked':len(exported),
                'bdd_nodes':len(nodes.nodes),'mismatched_outputs':mismatched}
    except (LimitExceeded,RecursionError):
        return {'status':'INCONCLUSIVE','method':'reduced ordered BDD','reason':'BDD limit reached'}


def prove_exported_hierarchy(circuit, workspace, mapping, pinmaps, max_nodes=300000):
    """Read each exported Xschem scope, expand its child instances, and prove
    its ideal Boolean outputs match the flattened CircuitVerse netlist.
    Cell truth functions come from the selected gate kind; no SPICE proof.
    """
    import re, json
    from pathlib import Path
    from .xschem_primitives import extract_pins
    root=Path(workspace)
    entries=json.loads((root/'docs/hierarchy_views.json').read_text())
    records={row['symbol'][:-4]:row for row in entries}
    by_scope={row['scope_id']:row for row in entries}
    top=by_scope[circuit.hierarchy['main']]['symbol'][:-4]
    reverse={}
    for kind,stem in mapping.items():
        reverse.setdefault(stem,[]).append(kind)
    if any(len(kinds)>1 for kinds in reverse.values()):
        return {'status':'INCONCLUSIVE','reason':'Multiple Boolean gate types share a mapped Xschem symbol; cannot infer primitive behavior from serialized symbols'}
    b=BDD(circuit.input_pins,max_nodes)
    src={n:b.vars[name] for n,name in circuit.inputs.items()}
    try:
        for gate in circuit.gates:
            src[gate.output]=b.gate(gate.kind,[src[i] for i in gate.inputs])
        total_gate_instances=0
        total_child_instances=0
        pattern=re.compile(r'^C \{([^}]+\.sym)\} ([-\d.]+) ([-\d.]+) 0 0 \{name=(xg\d+|xchild\d+)\}',re.M)
        wire_pattern=re.compile(r'^N ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+) \{lab=([^} ]+)\}',re.M)
        def evaluate_module(stem, inp, ancestors):
            nonlocal total_gate_instances,total_child_instances
            if stem in ancestors:raise CircuitError('Cycle in generated Xschem hierarchy: '+stem)
            rec=records.get(stem)
            if rec is None:raise CircuitError('Generated hierarchy references missing scope '+stem)
            sch=(root/'sch'/rec['schematic']).read_text()
            wires={}
            for m in wire_pattern.finditer(sch):
                for pair in ((m.group(1),m.group(2)),(m.group(3),m.group(4))):
                    xy=(round(float(pair[0])),round(float(pair[1])))
                    if xy in wires and wires[xy]!=m.group(5):
                        raise CircuitError('Conflicting generated Xschem net labels at '+str(xy))
                    wires[xy]=m.group(5)
            tasks=[]
            for m in pattern.finditer(sch):
                sym=Path(m.group(1)).stem
                center=(round(float(m.group(2))),round(float(m.group(3))))
                def net_for(pin,coords):
                    if pin not in coords:raise CircuitError('Missing pin '+pin+' on '+sym)
                    pos=coords[pin];xy=(center[0]+pos[0],center[1]+pos[1])
                    if xy not in wires:raise CircuitError('Unwired instance pin '+sym+'.'+pin)
                    return wires[xy]
                if m.group(4).startswith('xg'):
                    kinds=reverse.get(sym,[])
                    if not kinds:raise CircuitError('Unknown mapped primitive '+sym)
                    kind=kinds[0];spec=pinmaps[sym]['spec'];coords=pinmaps[sym]['coords']
                    ins=[net_for(n,coords) for n in spec['inputs']]
                    out=net_for(spec['output'],coords)
                    tasks.append(('gate',kind,ins,[out]))
                    total_gate_instances+=1
                else:
                    child=records.get(sym)
                    if not child:raise CircuitError('Unknown generated child '+sym)
                    coords=extract_pins(root/'sch'/child['symbol'])
                    ins=[net_for(p,coords) for p in child['inputs']]
                    outs=[net_for(p,coords) for p in child['outputs']]
                    tasks.append(('child',sym,ins,outs))
                    total_child_instances+=1
            values=dict(inp)
            remaining=list(tasks)
            while remaining:
                ready=[t for t in remaining if all(n in values for n in t[2])]
                if not ready:raise CircuitError('Undriven generated hierarchy nets in '+stem+': '+repr(remaining[:2]))
                for typ,target,ins,outs in ready:
                    if typ=='gate':computed=[b.gate(target,[values[n] for n in ins])]
                    else:
                        child=records[target]
                        child_values=evaluate_module(target,dict(zip(child['inputs'],[values[n] for n in ins])),ancestors+(stem,))
                        computed=[child_values[p] for p in child['outputs']]
                    for name,val in zip(outs,computed):
                        if name in values and values[name]!=val:
                            raise CircuitError('Conflicting hierarchy drivers on '+name)
                        values[name]=val
                    remaining.remove((typ,target,ins,outs))
            missing=[p for p in rec['outputs'] if p not in values]
            if missing:raise CircuitError('Undriven module output '+str(missing))
            return {p:values[p] for p in rec['outputs']}
        result=evaluate_module(top,dict(b.vars),())
        mismatched=[name for name,n in circuit.outputs.items() if result.get(name)!=src[n]]
        return {'status':'FAIL' if mismatched else 'PASS',
                'method':'reduced ordered BDD reading Xschem symbols, labelled nets and child instances',
                'scope':'hierarchical exported .sch views, ideal Boolean primitive behavior only',
                'outputs_checked':len(circuit.outputs),'gate_instances_read':total_gate_instances,
                'child_instances_read':total_child_instances,'bdd_nodes':len(b.nodes),
                'mismatched_outputs':mismatched}
    except (LimitExceeded,RecursionError):
        return {'status':'INCONCLUSIVE','method':'reduced ordered BDD','reason':'BDD node or recursion limit reached'}
