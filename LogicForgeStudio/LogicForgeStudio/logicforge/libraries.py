"""Conservative Liberty/LEF catalog reader and pre-layout timing approximations.

Liberty is a nested language; delimiters are scanned with balanced parentheses and
braces rather than assuming a flat regex. Unrecognized tables remain unavailable.
The LEF reader extracts only macro dimensions and pin names/directions.
"""
from __future__ import annotations
import re, math
from pathlib import Path
from .circuit import CircuitError


def no_comments(s):
    return re.sub(r'//[^\n]*|/\*.*?\*/', '', s, flags=re.S)

def blocks(data, keyword):
    """Return (name, block-content) for balanced named groups like cell(foo) {...}."""
    pat=re.compile(r'\b'+re.escape(keyword)+r'\s*\(\s*(?:"([^"]+)"|([^)]*?))\s*\)\s*\{')
    i=0
    while (m:=pat.search(data,i)):
        name=(m.group(1) or m.group(2) or '').strip()
        start=m.end(); pos=start;depth=1;quote=False;escape=False
        while pos<len(data) and depth:
            char=data[pos]
            if quote:
                if escape:escape=False
                elif char=='\\':escape=True
                elif char=='"':quote=False
            elif char=='"':quote=True
            elif char=='{':depth+=1
            elif char=='}':depth-=1
            pos+=1
        if depth:raise CircuitError(f'Unclosed {keyword}({name}) group')
        yield name,data[start:pos-1]
        i=pos

def attribute(body,key):
    m=re.search(r'\b'+re.escape(key)+r'\s*:\s*(?:"([^"]*)"|([^;,\n}]+))\s*;',body)
    return (m.group(1) if m.group(1)is not None else m.group(2).strip()) if m else None

def numeric(v):
    try:return float(v)
    except (ValueError,TypeError):return None

def parse_table(body, time_factor, cap_factor, templates):
    """Read lookup indices and values, with local indices taking precedence."""
    def indices(body,key):
        match=re.search(r'\b'+key+r'\s*\(\s*"([^"]+)"\s*\)',body,re.S)
        return [float(v) for v in re.findall(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?',match.group(1))] if match else []
    i1=indices(body,'index_1') or templates.get('index_1',[])
    i2=indices(body,'index_2') or templates.get('index_2',[])
    values=re.search(r'\bvalues\s*\((.*?)\)\s*;',body,re.S)
    rows=[]
    if values:
        for line in re.findall(r'"([^"]+)"',values.group(1),re.S):
            rows.append([float(v) for v in re.findall(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?',line)])
    if len(rows)==1 and i1 and i2 and len(rows[0])==len(i1)*len(i2):
        a=rows[0];rows=[a[i*len(i2):(i+1)*len(i2)] for i in range(len(i1))]
    if len(rows)==len(i1) and i2 and all(len(r)==len(i2) for r in rows):
        return {'slew_ns':[v*time_factor for v in i1], 'load_pf':[v*cap_factor for v in i2],
                'values_ns':[[v*time_factor for v in row] for row in rows]}
    if rows:return {'values_ns':[[v*time_factor for v in row] for row in rows]}
    return None


def interpolate(table,slew_ns,load_pf):
    """Bilinear interpolation inside the characterized grid; clamp endpoints."""
    if not table:return None
    x=table.get('slew_ns');y=table.get('load_pf');z=table.get('values_ns')
    if not x or not y or not z:return max(v for row in z for v in row) if z else None
    def span(points,v):
        if len(points)==1:return (0,0,0.)
        for i in range(len(points)-1):
            if v<=points[i+1]:
                dist=points[i+1]-points[i]
                return i,i+1, min(1.,max(0.,(v-points[i])/dist)) if dist else 0.
        return len(points)-2,len(points)-1,1.
    i,j,a=span(x,slew_ns);m,n,b=span(y,load_pf)
    return ((1-a)*((1-b)*z[i][m]+b*z[i][n])+a*((1-b)*z[j][m]+b*z[j][n]))


def parse_liberty(files):
    """Simple cell/pin catalog; reports capacitive loads in liberty units."""
    catalog={};info=[]
    for filename in files or []:
        p=Path(filename).expanduser().resolve()
        if not p.is_file():raise CircuitError(f'Liberty file not found: {p}')
        text=no_comments(p.read_text(errors='replace'))
        libs=list(blocks(text,'library'))
        if not libs:raise CircuitError(f'No Liberty library group in {p}')
        for libname,body in libs:
            unit=attribute(body,'capacitive_load_unit')
            # Liberty often uses capacitive_load_unit(1,pf) not attr
            m=re.search(r'capacitive_load_unit\s*\(\s*([0-9.eE+-]+)\s*,\s*([a-zA-Z]+)\s*\)',body)
            if m:unit=m.group(1)+m.group(2)
            factor=1.
            if unit:
                um=re.match(r'([0-9.eE+-]+)\s*(ff|pf|nf|f)',unit,re.I)
                if um:factor=float(um.group(1))*{'ff':.001,'pf':1.,'nf':1000.,'f':1e12}[um.group(2).lower()]
            timeunit=attribute(body,'time_unit') or '1ns'
            tmatch=re.match(r'([0-9.eE+-]+)\s*(ps|ns|us)',timeunit,re.I)
            t_factor=(float(tmatch.group(1))*{'ps':.001,'ns':1.,'us':1000.}[tmatch.group(2).lower()] if tmatch else 1.)
            templates={}
            for template_name,tablebody in blocks(body,'lu_table_template'):
                values={}
                for idx in ('index_1','index_2'):
                    mm=re.search(r'\b'+idx+r'\s*\(\s*"([^"]+)"\s*\)',tablebody,re.S)
                    if mm:values[idx]=[float(v) for v in re.findall(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?',mm.group(1))]
                templates[template_name]=values
            info.append({'library':libname,'file':str(p),'capacitance_unit':unit or '1pf (assumed)', 'time_unit':timeunit})
            for cellname,cb in blocks(body,'cell'):
                pins={};arcs=[]
                for pn,pb in blocks(cb,'pin'):
                    data={'direction':attribute(pb,'direction'), 'capacitance_pf':None,'max_capacitance_pf':None,'max_transition_ns':None}
                    for k,ou in [('capacitance','capacitance_pf'),('max_capacitance','max_capacitance_pf')]:
                        x=numeric(attribute(pb,k));data[ou]=x*factor if x is not None else None
                    x=numeric(attribute(pb,'max_transition'));data['max_transition_ns']=x*t_factor if x is not None else None
                    pins[pn]=data
                    for _,tb in blocks(pb,'timing'):
                        related=attribute(tb,'related_pin')
                        delays=[];tables={}
                        for group in ('cell_rise','cell_fall','rise_transition','fall_transition'):
                            for template,table in blocks(tb,group):
                                lookup=parse_table(table,t_factor,factor,templates.get(template,{}))
                                if lookup:
                                    tables[group]=lookup
                                    if group in ('cell_rise','cell_fall'):
                                        delays.extend(v for row in lookup.get('values_ns',[]) for v in row)
                        if related and delays:arcs.append({'from':related,'to':pn,'sample_delay_ns':max(delays),
                            'tables':tables,'kind':'characterized Liberty lookup, estimated slew and pin capacitance'})
                if cellname in catalog:raise CircuitError(f'Duplicate Liberty cell {cellname}')
                catalog[cellname]={'pins':pins,'timing_arcs':arcs,'area':numeric(attribute(cb,'area')),'source':str(p)}
    return {'libraries':info,'cells':catalog}


def parse_lef(files):
    catalog={}
    for filename in files or []:
        p=Path(filename).expanduser().resolve()
        if not p.is_file():raise CircuitError(f'LEF file not found: {p}')
        text=no_comments(p.read_text(errors='replace'))
        pat=re.compile(r'(?m)^\s*MACRO\s+(\S+)\s*$')
        matches=list(pat.finditer(text))
        for i,m in enumerate(matches):
            block=text[m.end():matches[i+1].start() if i+1<len(matches) else len(text)]
            stop=re.search(r'(?m)^\s*END\s+'+re.escape(m.group(1))+r'\s*$',block)
            if stop:block=block[:stop.start()]
            size=re.search(r'\bSIZE\s+([\d.]+)\s+BY\s+([\d.]+)\s*;',block,re.I)
            pins={}
            for pin in re.finditer(r'(?m)^\s*PIN\s+(\S+)\s*$',block):
                tail=block[pin.end():];end=re.search(r'(?m)^\s*END\s+'+re.escape(pin.group(1))+r'\s*$',tail)
                payload=tail[:end.start()] if end else ''
                direction=re.search(r'\bDIRECTION\s+(\w+)\s*;',payload,re.I)
                pins[pin.group(1)]=direction.group(1) if direction else '?'
            catalog[m.group(1)]={'size_um':[float(size.group(1)),float(size.group(2))] if size else None,'pins':pins,'source':str(p)}
    return catalog


def build_load_report(parts,c,kind_to_cell,catalog,external_pf=0.0,wire_pf=0.0):
    """Pre-layout net cap = sum(pin cap) + user estimate of wire/outload."""
    loads={};sinks={}; maxcap={};warn=[]
    for idx,(kind,ins,_) in enumerate(parts):
        cell=kind_to_cell.get(kind,'');desc=catalog.get(cell,{})
        ipins=[p for p,v in desc.get('pins',{}).items() if v['direction']=='input']
        for n,pin in zip(ins,ipins):
            sinks.setdefault(n,[]).append({'instance':idx,'cell':cell,'pin':pin,'cap_pf':desc['pins'][pin]['capacitance_pf'] or 0.0})
    for kind,ins,out in parts:
        cell=kind_to_cell.get(kind,'')
        desc=catalog.get(cell,{})
        outputs=[n for n,v in desc.get('pins',{}).items() if v['direction']=='output']
        if outputs:maxcap[out]=desc['pins'][outputs[0]].get('max_capacitance_pf')
    for net,items in sinks.items():
        total=sum(s['cap_pf'] for s in items)+wire_pf+(external_pf if net in c.outputs.values() else 0)
        cap=maxcap.get(net)
        loads[str(net)]={'fanout':len(items),'estimated_cap_pf':round(total,6),'max_driver_cap_pf':cap}
        if cap is not None and total>cap:
            warn.append({'net':str(net),'estimated_cap_pf':total,'max_driver_cap_pf':cap,'excess_pf':total-cap})
    return {'method':'pre-layout pin capacitances + user-specified estimated wiring / external capacitance; no extracted parasitics','loads':loads,'violations':warn}


def prelayout_paths(parts,c,mapping,catalog,load_report,default_delay_ns=None,input_slew_ns=.05):
    """Max-arrival screening using Liberty lookup tables (when characterized).

    No setup constraints, routed parasitics, interconnect RC, or clock networks.
    The result is a *screening estimate*, not standards-compliant STA.
    """
    arrival={n:0. for n in c.inputs};slew={n:input_slew_ns for n in c.inputs};parent={};rows=[]
    for idx,(kind,ins,out) in enumerate(parts):
        cell=mapping.get(kind,'');desc=catalog.get(cell,{})
        outpf=load_report['loads'].get(str(out),{}).get('estimated_cap_pf',0.)
        best=(-1.,None,None,None)
        for n in ins:
            a=arrival.get(n)
            if a is None:continue
            arcs=[arc for arc in desc.get('timing_arcs',[]) if arc.get('to') in desc.get('pins',{})]
            delays=[];slews=[]
            for arc in arcs:
                tables=arc.get('tables',{})
                delay=max([v for v in (interpolate(tables.get('cell_rise'),slew.get(n,input_slew_ns),outpf),
                                  interpolate(tables.get('cell_fall'),slew.get(n,input_slew_ns),outpf)) if v is not None],default=arc['sample_delay_ns'])
                delays.append(delay)
                slews.extend([v for v in (interpolate(tables.get('rise_transition'),slew.get(n,input_slew_ns),outpf),
                                          interpolate(tables.get('fall_transition'),slew.get(n,input_slew_ns),outpf)) if v is not None])
            delay=max(delays) if delays else default_delay_ns
            if delay is not None and a+delay>best[0]:best=(a+delay,n,delay,max(slews,default=input_slew_ns))
        if best[1] is not None and all(arrival.get(n) is not None for n in ins):
            arrival[out]=best[0];parent[out]=best[1];slew[out]=best[3]
        else:arrival[out]=None
        rows.append({'net':str(out),'cell':cell,'delay_ns':round(best[2],5) if best[2] is not None else None,
                     'arrival_ns':round(arrival[out],5) if arrival[out] is not None else None,
                     'estimated_output_slew_ns':round(slew[out],5) if out in slew else None,'load_pf':outpf})
    maxarrival=None;critical=[];critical_net=None
    for pin,net in c.outputs.items():
        t=arrival.get(net)
        if t is not None and (maxarrival is None or t>maxarrival):
            maxarrival=t;critical=[pin];critical_net=net
        elif t is not None and t==maxarrival:critical.append(pin)
    chain=[];n=critical_net
    while n is not None:
        chain.append(str(n));n=parent.get(n)
    chain.reverse()
    return {'method':'Pre-layout Liberty table interpolation with estimated output capacitances and slew; not physical STA',
            'maximum_arrival_ns':maxarrival,'critical_outputs':critical,'critical_path_nets':chain,
            'steps':rows,'cells_without_timing':sorted(set(x['cell'] for x in rows if x['arrival_ns'] is None))}


def insert_capacitance_repeaters(parts,output_nets,max_fanout,names,mapping,manifest,catalog,wire_pf=0.,output_pf=0.,priority_nets=()):
    """Insert local tree branches for characterized over-capacitance nets.

    Only uses max_capacitance and sink pin capacitances. Does not model slew,
    actual routing, or dynamic behavior; timing remains a prelayout screening.
    If cells are uncharacterized, explicit fanout fallback is used.
    """
    from .builder import insert_repeaters
    from collections import defaultdict
    p=[(k,list(inp),out) for k,inp,out in parts]
    sinks=defaultdict(list);driver={}
    for j,(kind,inputs,out) in enumerate(p):
        driver[out]=kind
        for i,net in enumerate(inputs):sinks[net].append((j,i))
    if not catalog or 'Buffer' not in mapping or mapping['Buffer'] not in catalog:
        n,rows=insert_repeaters(parts,output_nets,max_fanout,names)
        return n,[{'method':'fanout-fallback; missing characterized buffer',**x} for x in rows]
    buff= catalog[mapping['Buffer']]
    bip=[v for v in buff['pins'].values() if v.get('direction')=='input']
    bop=[v for v in buff['pins'].values() if v.get('direction')=='output']
    if not bip or not bop or bip[0].get('capacitance_pf') is None or bop[0].get('max_capacitance_pf') is None:
        n,rows=insert_repeaters(parts,output_nets,max_fanout,names)
        return n,[{'method':'fanout-fallback; incomplete buffer Liberty data',**x} for x in rows]
    binpf=bip[0]['capacitance_pf']; bmax=bop[0]['max_capacitance_pf']
    if bmax<=0 or binpf<=0:raise CircuitError('Buffer Liberty capacitance must be positive')
    nextnet=min([-100000]+[n for k,ins,out in p for n in ins+[out]])-1
    inserted=[]
    priority_nets=set(priority_nets)
    def pin_pf(kind,idx):
        spec=manifest.get(kind,{}).get('pin_mapping',{})
        ports=spec.get('inputs') or []
        cell=catalog.get(mapping.get(kind,''),{})
        if idx<len(ports):return (cell.get('pins',{}).get(ports[idx],{}).get('capacitance_pf') or 0.)
        return 0.
    for net,loads in list(sinks.items()):
        kind=driver.get(net)
        if kind is None:continue  # primary input pins have no characterized driver
        desc=catalog.get(mapping.get(kind,''),{})
        outs=[v for v in desc.get('pins',{}).values() if v.get('direction')=='output']
        if not outs or outs[0].get('max_capacitance_pf') is None:continue
        maxload=outs[0]['max_capacitance_pf']
        needs=lambda ls,limit: len(ls)>max_fanout or sum(pin_pf(p[a][0],b) for a,b in ls)+wire_pf+(output_pf if net in output_nets else 0)>limit
        cap=sum(pin_pf(p[a][0],b) for a,b in loads)+wire_pf+(output_pf if net in output_nets else 0)
        if not needs(loads,maxload) and not (net in priority_nets and cap>maxload*.70):continue
        # split load into branches sized to the buffer drive limits, then buffer
        # source as needed. Stop if characterized buffer cannot drive any sink.
        chunks=[];chunk=[];cap=wire_pf
        for sink in sorted(loads,key=lambda pair:pin_pf(p[pair[0]][0],pair[1]),reverse=True):
            load=pin_pf(p[sink[0]][0],sink[1])
            if load+wire_pf>bmax:raise CircuitError('Buffer max_capacitance is below a single sink load')
            if chunk and (cap+load>bmax or len(chunk)>=max_fanout):
                chunks.append(chunk);chunk=[];cap=wire_pf
            chunk.append(sink);cap+=load
        if chunk:chunks.append(chunk)
        pending=[]
        for chunk in chunks:
            out=nextnet;nextnet-=1
            newidx=len(p);p.append(('Buffer',[net],out));names[out]=f'buffer_{abs(out)}'
            for i,pos in chunk:p[i][1][pos]=out
            pending.append((newidx,0))
            inserted.append({'method':'characterized max_capacitance + input pin loads','driven_net':names.get(net,str(net)),
                             'new_net':names[out],'branch_loads':len(chunk),'estimated_branch_pf':round(sum(pin_pf(p[i][0],pos) for i,pos in chunk)+wire_pf,6)})
        # If original source can't drive all buffer *input caps*, build another
        # level. The port load (if any) remains directly attached to source.
        seen=0
        while len(pending)>max_fanout or len(pending)*binpf+wire_pf+(output_pf if net in output_nets else 0)>maxload:
            seen+=1
            if seen>20:raise CircuitError('Cannot satisfy estimated load with this buffer cell; check max capacitance and external output loads')
            if binpf+wire_pf>bmax:raise CircuitError('Buffer cannot drive one other buffer at estimated wire cap')
            group_size=min(max_fanout,max(2,int((bmax-wire_pf)//binpf)))
            if group_size<2:raise CircuitError('Buffer cannot branch with provided capacitance and fanout settings')
            current=pending;pending=[]
            for start in range(0,len(current),group_size):
                group=current[start:start+group_size]
                out=nextnet;nextnet-=1
                newidx=len(p);p.append(('Buffer',[net],out));names[out]=f'buffer_{abs(out)}'
                for idx,pos in group:p[idx][1][pos]=out
                pending.append((newidx,0))
                inserted.append({'method':'buffer level','driven_net':names.get(net,str(net)),'new_net':names[out],'branch_loads':len(group)})
            if len(pending)==len(current):raise CircuitError('Unable to reduce fanout by inserting repeaters')
    from .builder import order_parts
    return order_parts(p,[n for n in set(n for k,ins,o in p for n in ins) if n not in set(o for k,ins,o in p)]),inserted


def insert_timing_repeaters(parts, output_nets, max_fanout, names, mapping, manifest,
                            catalog, wire_pf=0.0, output_pf=0.0,
                            input_slew_ns=0.05, min_gain_ns=0.02):
    """Optional Liberty-guided buffer insertion for characterized drivers.

    Builds load-constrained trees and estimates before/after cell delay using
    interpolated Liberty tables. No routed RC, setup constraints, or STA.
    Never inserts a buffer solely because a fanout threshold was crossed when
    the projected delay increases and the driver is within characterized limits.
    """
    from collections import defaultdict
    from .builder import order_parts

    if not catalog:
        raise CircuitError('Timing-guided repeaters need a Liberty library. Use fanout mode for uncharacterized custom gates.')
    if not 2 <= max_fanout <= 32:
        raise CircuitError('Repeater max fanout must be 2..32')
    if min(wire_pf, output_pf, min_gain_ns, input_slew_ns) < 0:
        raise CircuitError('Repeater capacitance, delay threshold and input slew must be nonnegative')
    if 'Buffer' not in mapping or mapping['Buffer'] not in catalog:
        raise CircuitError('Timing-guided repeaters need Liberty characterization for the selected Buffer cell')

    def input_pins(kind):
        return manifest.get(kind, {}).get('pin_mapping', {}).get('inputs', [])

    def out_pin(kind):
        return manifest.get(kind, {}).get('pin_mapping', {}).get('output')

    def input_cap(kind, idx):
        desc = catalog.get(mapping.get(kind), {})
        pins = input_pins(kind)
        if idx >= len(pins):
            return None
        return desc.get('pins', {}).get(pins[idx], {}).get('capacitance_pf')

    def output_desc(kind):
        return catalog.get(mapping.get(kind), {}).get('pins', {}).get(out_pin(kind), {})

    def delay(kind, cap):
        cell = catalog.get(mapping.get(kind), {})
        arcs = cell.get('timing_arcs', [])
        if not arcs:
            return None
        delays = []
        for arc in arcs:
            tables = arc.get('tables', {})
            candidates = [interpolate(tables.get(t), input_slew_ns, cap)
                          for t in ('cell_rise', 'cell_fall')]
            vals = [v for v in candidates if v is not None]
            if vals:
                delays.append(max(vals))
            elif arc.get('sample_delay_ns') is not None:
                delays.append(arc['sample_delay_ns'])
        return max(delays) if delays else None

    buffer_in = input_cap('Buffer', 0)
    buffer_out = output_desc('Buffer')
    buffer_max = buffer_out.get('max_capacitance_pf')
    if buffer_in is None or buffer_in <= 0 or buffer_max is None or buffer_max <= 0 or delay('Buffer', buffer_in) is None:
        raise CircuitError('Selected Buffer needs positive Liberty input capacitance, output max_capacitance, and delay arcs')

    new = [[kind, list(inputs), out] for kind, inputs, out in parts]
    driver = {out: kind for kind, ins, out in new}
    sinks = defaultdict(list)
    for index, (_, inputs, _) in enumerate(new):
        for pos, net in enumerate(inputs):
            sinks[net].append((index, pos))

    output_nets = set(output_nets)
    next_net = min([-100000] + [x for _, ins, out in new for x in ins + [out]]) - 1
    reports = []
    for net, original in list(sinks.items()):
        kind = driver.get(net)
        if kind is None or not original:
            continue  # external source drive strength is not characterized
        maximum = output_desc(kind).get('max_capacitance_pf')
        if maximum is None or maximum <= 0:
            continue  # never pretend to know strength of an uncharacterized driver
        caps = [input_cap(new[i][0], pos) for i, pos in original]
        if any(c is None for c in caps):
            continue
        ext = output_pf if net in output_nets else 0
        direct_cap = sum(caps) + wire_pf + ext
        before = delay(kind, direct_cap)
        if before is None:
            continue
        over_limit = direct_cap > maximum
        # Propose a load-bounded buffer tree without touching the actual netlist.
        if len(original) <= 1 and not over_limit:
            continue
        virtual = []
        current = [(i, pos, float(cap)) for (i, pos), cap in zip(original, caps)]
        predicted_buf_delay = 0.0
        level = 0
        failed = False
        while True:
            level += 1
            if level > 20:
                failed = True
                break
            branches = []
            group = []
            size = wire_pf
            for sink in sorted(current, key=lambda row: -row[2]):
                if sink[2] + wire_pf > buffer_max:
                    failed = True
                    break
                if group and (len(group) >= max_fanout or size + sink[2] > buffer_max):
                    branches.append(group)
                    group = []
                    size = wire_pf
                group.append(sink)
                size += sink[2]
            if failed:
                break
            if group:
                branches.append(group)
            if len(branches) >= len(current) and level > 1:
                failed = True
                break
            next_level = []
            worst = 0.0
            for group in branches:
                branch_cap = wire_pf + sum(s[2] for s in group)
                branch_delay = delay('Buffer', branch_cap)
                if branch_delay is None:
                    failed = True
                    break
                worst = max(worst, branch_delay)
                virtual.append((group, branch_cap, level))
                next_level.append((len(virtual)-1, -1, float(buffer_in)))
            if failed:
                break
            predicted_buf_delay += worst
            source_cap = len(next_level) * buffer_in + wire_pf + ext
            if source_cap <= maximum and len(next_level) <= max_fanout:
                break
            if len(next_level) >= len(current):
                failed = True
                break
            current = next_level
        if failed:
            if over_limit:
                raise CircuitError(f'No feasible characterized buffer tree for {names.get(net, net)}')
            continue
        after_root = delay(kind, source_cap)
        if after_root is None:
            continue
        after = after_root + predicted_buf_delay
        gain = before - after
        if not over_limit and gain < min_gain_ns:
            continue
        # Commit only the accepted tree. Every virtual level points to the
        # already-created instances of the previous level.
        new_buffer_indices = {}
        for virtual_idx, (group, branch_cap, lvl) in enumerate(virtual):
            out = next_net
            next_net -= 1
            instance_index = len(new)
            new.append(['Buffer', [net], out])
            names[out] = f'repeater_{abs(out)}'
            new_buffer_indices[virtual_idx] = instance_index
            for sink_idx, sink_pos, _ in group:
                if sink_pos == -1:
                    actual = new_buffer_indices[sink_idx]
                    new[actual][1][0] = out
                else:
                    new[sink_idx][1][sink_pos] = out
            reports.append({
                'method':'Liberty delay-guided',
                'driven_net':names.get(net, str(net)), 'new_net':names[out],
                'level':lvl, 'branch_loads':len(group),
                'estimated_branch_pf':round(branch_cap, 6),
                'estimated_original_delay_ns':round(before, 6),
                'estimated_buffered_delay_ns':round(after, 6),
                'estimated_gain_ns':round(gain, 6),
                'reason':'driver max capacitance exceeded' if over_limit else 'projected cell-delay improvement',
            })
    input_nets = {i for _, ins, _ in new for i in ins} - {out for _, _, out in new}
    return order_parts([(k, ins, out) for k, ins, out in new], input_nets), reports
