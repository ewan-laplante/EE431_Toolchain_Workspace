"""Generic Xschem workspace exporter: flat combinational CircuitVerse gate networks."""
from __future__ import annotations
import collections, csv, datetime, hashlib, json, os, re, shutil, tempfile, zipfile
from pathlib import Path
from types import SimpleNamespace
from .circuit import CircuitError, Gate, KINDS, choose_buses, parse_cv
from .reference import Reference, generate_vectors
from . import xschem_primitives as legacy
from .processes import resolved_process
from .cell_mapping import read_spice_library, validate_gate_sources, map_config_for
from .equivalence import prove_parts, prove_exported_schematic, prove_exported_hierarchy
from .libraries import parse_liberty, parse_lef, build_load_report, prelayout_paths, insert_capacitance_repeaters, insert_timing_repeaters

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'assets'


def slug(value: str) -> str:
    s = re.sub(r'[^A-Za-z0-9_]+', '_',value).strip('_')
    return s[:65] or 'Circuit'


def discover_cells(locations: list[str|Path], extras=None) -> dict[str,dict[str,Path]]:
    """Recursive discovery, deterministic and collision-safe (including zip-extracted dirs)."""
    found=collections.defaultdict(dict)
    sources=[]
    for path in list(locations or [])+list(extras or []):
        p=Path(path).expanduser().resolve()
        if not p.exists():raise CircuitError(f'Cell source not found: {p}')
        if p.is_dir():sources.extend(f for f in sorted(p.rglob('*')) if f.is_file() and f.suffix in ('.sym','.sch'))
        elif p.suffix in ('.sym','.sch'):sources.append(p)
    for p in sources:
        if p.suffix in found[p.stem] and found[p.stem][p.suffix].resolve()!=p.resolve():
            raise CircuitError(f'Ambiguous duplicate {p.name}: {found[p.stem][p.suffix]} and {p}. Rename/remove one copy.')
        found[p.stem][p.suffix]=p
    for name,pair in found.items():
        missing={'.sym','.sch'}-set(pair)
        if missing:raise CircuitError(f'{name}: missing partner file {", ".join(missing)}')
    return dict(found)


def gate_settings(config):
    defaults={kind:name for kind,(name,_) in KINDS.items()}
    defaults['Buffer']='BUF'
    return defaults | config.get('cell_map',{})


def port_spec_for(name, config):
    return config.get('cell_pins',{}).get(name,{'inputs':['A','B'] if name not in ('Inverter','BUF') else ['A'],
                                                'output':'Y','vdd':'VDD','gnd':'GND'})


def normalize_cells(cells,required_kinds,config,sch_dir:Path,process):
    used_names={map_config_for(k,config,process)['cell'] for k in required_kinds
                if map_config_for(k,config,process)['source']=='custom'}
    # Copy only selected custom cells plus their recursively used subcircuits.
    queue=list(used_names)
    while queue:
        name=queue.pop()
        if name not in cells:raise CircuitError(f'Missing custom {name}.sch/.sym pair')
        for linked in re.findall(r'^C \{([^}]+\.sym)\}',cells[name]['.sch'].read_text(),re.M):
            if linked.startswith(('devices/','sky130_fd_pr/','gf180mcu_fd_pr/','sky130_fd_sc_')):continue
            stem=Path(linked).stem
            if stem not in cells:raise CircuitError(f'{name}.sch depends on missing {linked} .sym/.sch pair')
            if stem not in used_names:used_names.add(stem);queue.append(stem)
    for cell in used_names:
        if cell not in cells:
            raise CircuitError(f'Missing custom cell {cell}.sch/.sym for supported CircuitVerse gate. Provide it recursively or configure cell_map.')
    pinmaps={}
    for name in sorted(used_names):
        pair=cells[name]
        # A source cell may instantiate other source cells. Check these transitive dependencies.
        for linked in re.findall(r'^C \{([^}]+\.sym)\}',pair['.sch'].read_text(),re.M):
            if linked.startswith(('devices/','sky130_fd_pr/','gf180mcu_fd_pr/','sky130_fd_sc_')):continue
            if Path(linked).stem not in cells:
                raise CircuitError(f'{name}.sch needs nested custom cell {linked}; provide its .sch/.sym pair')
        pins=legacy.extract_pins(pair['.sym'])
        # Duplicate transistor instances in a source cell should be repaired at source.
        locations={}
        for dev,x,y in re.findall(r'^C \{(sky130_fd_pr/[^}]+\.sym)\} ([-\d.]+) ([-\d.]+)',pair['.sch'].read_text(),re.M):
            coord=(float(x),float(y))
            if coord in locations:
                raise CircuitError(f'{name}.sch overlaps two SKY130 transistors at {coord}; fix the original cell and rerun')
            locations[coord]=dev
        spec=port_spec_for(name,config)
        pinmaps[name]={'coords':pins,'spec':spec}
        text=pair['.sym'].read_text()
        if not re.search(r'(?m)^K \{', text):
            raise CircuitError(f'{name}.sym has no Xschem K symbol attribute block')
        # Keep source symbol graphic/pin order but force hierarchical subcircuit classification.
        # When spice_pin ordering is absent, assign deterministic order from the .sym B 5 records.
        pin_lines=re.findall(r'(?m)^B 5 [^\n]*\{[^}]*\}',text)
        existing=[re.search(r'spice_pin=(\d+)',line) for line in pin_lines]
        if not all(existing):
            order=iter(range(1,len(pin_lines)+1))
            def assign_pin(m):
                line=m.group(0)
                value=next(order)
                line=re.sub(r'\s+spice_pin=\d+','',line)
                return line[:-1]+f' spice_pin={value}'+line[-1:]
            text=re.sub(r'(?m)^B 5 [^\n]*\{[^}]*\}',assign_pin,text)
        elif len({m.group(1) for m in existing})!=len(existing):
            raise CircuitError(f'{name}.sym contains duplicate spice_pin numbers')
        text=re.sub(r'(?ms)^K \{.*?\}',
                    'K {type=subcircuit\nformat="@name @pinlist @symname"\ntemplate="name=x1"\n}',text,count=1)
        (sch_dir/f'{name}.sym').write_text(text)
        shutil.copy2(pair['.sch'],sch_dir/f'{name}.sch')
    return pinmaps


def get_parts(c,config):
    """Lower n-input associative gates into a sequence of custom 2-input cells.

    This preserves logic but not the literal topology of n-input CircuitVerse symbols.
    """
    cells=gate_settings(config)
    nextnet=-1
    parts=[]
    aliases={}
    for gate in c.gates:
        ins=[aliases.get(n,n) for n in gate.inputs]
        if gate.kind == 'Buffer' and cells[gate.kind]=='BUF' and config.get('wire_buffers',False):
            aliases[gate.output]=ins[0]
            continue
        kind=gate.kind
        if len(ins)==2 or len(ins)==1:
            parts.append((kind, ins,gate.output));continue
        # Gate arity > 2. NAND/NOR/XNOR are inversion of a fold, not pairwise NAND folds.
        associative={'AndGate':'AndGate','OrGate':'OrGate','XorGate':'XorGate',
                     'NandGate':'AndGate','NorGate':'OrGate','XnorGate':'XorGate'}
        if kind not in associative:raise CircuitError(f'Unsupported gate arity {kind} x{len(ins)}')
        primary=associative[kind]
        temp=ins[0]
        for i,n in enumerate(ins[1:]):
            last=i==len(ins)-2 and primary==kind
            out=gate.output if last else nextnet
            if not last:nextnet-=1
            parts.append((primary,[temp,n],out))
            temp=out
        if primary!=kind:parts.append(('NotGate',[temp],gate.output))
    return parts,aliases


def symbol_map_for_parts(parts,config,cells):
    mapping=gate_settings(config)
    needed={k for k,_,_ in parts}
    # Optional XNOR implementation from a XOR and an inverter when no XNOR custom gate.
    if 'XnorGate' in needed and mapping['XnorGate'] not in cells and 'XOR' in cells and 'Inverter' in cells:
        newest=-10000000; result=[]
        for k,ns,out in parts:
            if k=='XnorGate':
                result.append(('XorGate',ns,newest));result.append(('NotGate',[newest],out));newest-=1
            else:result.append((k,ns,out))
        parts=result
    needed={k for k,_,_ in parts}
    for k in needed:
        if mapping[k] not in cells:raise CircuitError(f'Missing {mapping[k]} custom .sch/.sym for {k}')
    return parts,needed


def insert_repeaters(parts, output_nets, max_fanout, names):
    """Insert buffered fanout trees, without altering any Boolean signal value.

    Counts gate-input loads only and reserves direct output-port connections.
    This is NOT capacitance estimation or timing closure.
    """
    if not 2<=max_fanout<=32:raise CircuitError('Repeater max fanout must be 2..32')
    new=[[k,list(ins),out] for k,ins,out in parts]
    sink_map=collections.defaultdict(list)
    for idx,(_,ins,_) in enumerate(new):
        for pos,net in enumerate(ins):sink_map[net].append((idx,pos))
    port_load=collections.Counter(output_nets)
    netids=[n for _,ins,out in new for n in ins+[out] if isinstance(n,int)]
    nextnet=min([-100000]+netids)-1
    report=[]
    for net,sinks in list(sink_map.items()):
        reserve=port_load.get(net,0)
        if len(sinks)+reserve<=max_fanout:continue
        if reserve>=max_fanout:raise CircuitError(f'{names.get(net,net)} has too many direct output ports for selected fanout')
        original=len(sinks)
        current=sinks
        while len(current)+reserve>max_fanout:
            next_level=[]
            for i in range(0,len(current),max_fanout):
                group=current[i:i+max_fanout]
                branch=nextnet;nextnet-=1
                idx=len(new);new.append(['Buffer',[net],branch])
                names[branch]=f'buf_{abs(branch)}'
                for parent,pin in group:new[parent][1][pin]=branch
                next_level.append((idx,0))
                report.append({'driven_net':names.get(net,str(net)),
                               'new_net':names[branch],'branch_loads':len(group),
                               'fanout_limit':max_fanout})
            current=next_level
    return [(k,ins,out) for k,ins,out in new],report


def order_parts(parts,input_nets):
    ready=set(input_nets);waiting=list(parts);ordered=[]
    while waiting:
        available=[p for p in waiting if all(n in ready for n in p[1])]
        if not available:raise CircuitError('Could not topologically order repeater/tree connections')
        for p in available:
            ordered.append(p);ready.add(p[2]);waiting.remove(p)
    return ordered


def create_schematic(c,parts,aliases,pinmaps,config,sch_dir,module,mapping,extra_names=None,port_inputs=None,port_outputs=None,child_symbols=None):
    d=legacy.Drawing(f'{c.name} | generic combinational conversion')
    d.text(f'CV logic: {len(c.gates)} gates; generated instances: {len(parts)} | verify against independent reference',100,-260,'.52')
    names=dict(c.net_names)
    names.update(extra_names or {})
    # A child output may directly drive a parent output. Both must share one
    # Xschem net label (the externally visible output name).
    for port,net in c.outputs.items():
        if net in c.inputs and port in (port_outputs or c.output_pins):
            names[net]=port
    for i,(k,ins,out) in enumerate(parts):
        names.setdefault(out,f'net_fold_{i:03d}')
    levels={n:0 for n in c.inputs}
    rows=collections.defaultdict(list)
    for idx,(kind,ins,out) in enumerate(parts):
        dep=1+max(levels[n] for n in ins)
        levels[out]=dep
        rows[dep].append((idx,kind,ins,out))
    for dep,stage in sorted(rows.items()):
        x=280+(dep-1)*670
        d.text(f'LEVEL {dep}',x-90,-110,'.48')
        for row,(idx,kind,ins,out) in enumerate(stage):
            y=220+row*260
            stem=mapping[kind]
            pinmap=pinmaps[stem]
            spec=pinmap['spec'];coord=pinmap['coords']
            if len(ins)>len(spec['inputs']):
                raise CircuitError(f'Cell {stem} needs {len(ins)} inputs but mapping offers only {len(spec["inputs"])}')
            d.add(f'C {{{stem}.sym}} {x} {y} 0 0 {{name=xg{idx+1:05d}}}\n')
            d.text(names[out],x-90,y-95,'.38')
            for pin,net in zip(spec['inputs'],ins):
                px,py=coord[pin];ax,ay=x+px,y+py;lab=names[aliases.get(net,net)]
                d.wire(ax,ay,ax-110,ay,lab);d.label(ax-110,ay,lab)
            px,py=coord[spec['output']];ax,ay=x+px,y+py
            lab=names[out]
            d.wire(ax,ay,ax+135,ay,lab);d.label(ax+135,ay,lab)
            for name,vertical in ((spec.get('vdd'),-90),(spec.get('gnd'),90)):
                if name and name in coord:
                    px,py=coord[name];ax,ay=x+px,y+py
                    d.wire(ax,ay,ax+50,ay,name);d.wire(ax+50,ay,ax+50,ay+vertical,name)
                    d.label(ax+50,ay+vertical,name)
            for pin,rail in spec.get('supplies',{}).items():
                if pin in coord:
                    px,py=coord[pin];ax,ay=x+px,y+py
                    d.wire(ax,ay,ax+65,ay,rail);d.label(ax+65,ay,rail)
    # Hierarchical child blocks are physically instantiated, with their ports
    # connected to named local nets. Their transistor hierarchy remains intact.
    for ci, child in enumerate(child_symbols or []):
        x=350+(ci%3)*1100; y=1200+((ci//3)+1)*700+max((len(v) for v in rows.values()),default=1)*260
        sym=child['symbol'];pos=legacy.extract_pins(sch_dir/f'{sym}.sym')
        d.add(f'C {{{sym}.sym}} {x} {y} 0 0 {{name=xchild{ci+1:03d}}}\n')
        for idx,name in enumerate(child['input_names']):
            pin=pos[name];px=x+pin[0];py=y+pin[1]
            tag=child.get('input_net_labels',[])[idx] if child.get('input_net_labels') else f'child_{child["index"]}_in_{idx}'
            d.wire(px,py,px-125,py,tag);d.label(px-125,py,tag)
        for idx,name in enumerate(child['output_names']):
            pin=pos[name];px=x+pin[0];py=y+pin[1]
            tag=child.get('output_net_labels',[])[idx] if child.get('output_net_labels') else f'child_{child["index"]}_out_{idx}'
            d.wire(px,py,px+125,py,tag);d.label(px+125,py,tag)
        for rail in ('VDD','GND'):
            px,py=pos[rail];px+=x;py+=y
            ty=py-95 if rail=='VDD' else py+95
            d.wire(px,py,px,ty,rail);d.label(px,ty,rail)
    y0=600+max((len(v) for v in rows.values()),default=1)*260
    y0=max(y0,1400)
    for side,pins in [('ipin',port_inputs if port_inputs is not None else c.input_pins),('opin',port_outputs if port_outputs is not None else c.output_pins)]:
        d.text('INPUT INTERFACE' if side=='ipin' else 'OUTPUT INTERFACE',100,y0-90,'.56')
        for i,name in enumerate(pins):
            d.port(name,200+(i%8)*440,y0+(i//8)*120,side)
        if side=='opin':
            for name,source in c.outputs.items():
                if name not in pins:continue
                if source in aliases or source in c.inputs:
                    actual=names[aliases.get(source,source)]
                    if actual!=name:
                        # Explicit bridging net for a direct pass-through output.
                        d.wire(80,y0+((len(pins)+7)//8)*120+100,320,y0+((len(pins)+7)//8)*120+100,actual)
                        d.label(80,y0+((len(pins)+7)//8)*120+100,name)
        y0+=((len(pins)+7)//8)*120+240
    for i,power in enumerate(['VDD','GND']):d.port(power,200+i*400,y0,'iopin')
    d.save(sch_dir/f'{module}.sch')


def testbench(sch_dir,module,pins,inputs,outputs,vectors,mode,period_ns=100,vdd=1.8,spice_includes=()):
    d=legacy.Drawing(f'{module} / {mode} transistor-level verification')
    d.text(f'{len(vectors)} vectors | {vdd:g} V | {period_ns:g} ns each',100,-250,'.52')
    x,y=3750,1600
    d.add(f'C {{{module}.sym}} {x} {y} 0 0 {{name=xDUT}}\n')
    for n,(name) in enumerate(inputs):
        sx=250+(n%6)*530;sy=200+(n//6)*260
        values=[v[name] for v in vectors]
        # PWL edges, with value held 0.1 ns before and after transitions.
        expr=[f'0n {values[0]*vdd:g}']
        for i in range(1,len(values)):
            if values[i]!=values[i-1]:
                t=i*period_ns
                expr.extend([f'{t-0.1:g}n {values[i-1]*vdd:g}',f'{t:g}n {values[i]*vdd:g}'])
        expr.append(f'{len(values)*period_ns:g}n {values[-1]*vdd:g}')
        # Empty spaces and quotes in Xschem properties carefully quoted.
        source=f'PWL({" ".join(expr)})'
        d.add(f'C {{TB_VSOURCE.sym}} {sx} {sy} 0 0 {{name=V{slug(name)} value="{source}"}}\n')
        d.wire(sx,sy-55,sx,sy-130,name);d.label(sx,sy-130,name)
        d.wire(sx,sy+55,sx,sy+115,'0');d.label(sx,sy+115,'0')
    legacy.place_stubs(d,(x,y),pins,inputs,outputs,ground='0')
    supply=max(3300,200+((len(inputs)+5)//6)*260+250)
    d.add(f'C {{TB_VSOURCE.sym}} 250 {supply} 0 0 {{name=VSUP value={vdd:g}}}\n')
    d.wire(250,supply-55,250,supply-130,'VDD');d.label(250,supply-130,'VDD')
    d.wire(250,supply+55,250,supply+115,'0');d.label(250,supply+115,'0')
    wave=f'{module}_{mode}_transient.dat'
    cols=' '.join(f'v({n.lower()})' for n in inputs+outputs)
    duration=len(vectors)*period_ns
    includes=''.join(f'.include ../libraries/{name}\n' for name in spice_includes)
    d.add('C {TB_SPICE_COMMANDS.sym} 500 3900 0 0 {name=NGSPICE\nvalue="'
          '* LOGICFORGE_MODEL_CONFIG_BEGIN\n'
          '* LOGICFORGE_MODEL_CONFIG_END\n'
          +includes+
          '.temp 27\n.options reltol=1e-4\n.control\nset wr_singlescale\nset wr_vecnames\noption numdgt=15\n'
          f'tran 2n {duration:g}n 0 2n\nwrdata {wave} {cols}\n.endc"\n}}\n')
    tb=f'{module}_tb_{mode}'
    d.save(sch_dir/f'{tb}.sch')
    return {'testbench':tb,'waveform':wave,'cases':len(vectors),'inputs':inputs,'outputs':outputs,
            'period_ns':period_ns,'vdd':vdd,'vector_file':f'{mode}_vectors.csv'}


def generate_hierarchy(cv,project,destination,pinmaps,config,mapping,repeaters_on,max_fanout):
    """Generate separate schematic and symbol per saved CircuitVerse scope."""
    from .hierarchy import scope_as_faux_project, child_instances, prepare_project
    from .circuit import parse_cv
    original=json.loads(Path(cv).read_text())
    scopes=original['scopes'];lookup={str(s.get('id',i)):s for i,s in enumerate(scopes)}
    from .hierarchy import ref_id
    referenced={ref_id(inst,lookup) for scope in scopes for inst in scope.get('SubCircuit',[])}
    roots=set(lookup)-referenced
    main=next(iter(roots)) if len(roots)==1 else str(original.get('focussedCircuit') or scopes[0].get('id',0))
    if main not in lookup:main=str(scopes[0].get('id',0))
    names={ident: (f'{project}_custom' if ident==main else 'LF_scope_'+slug(ident)) for ident in lookup}
    records=[];buffer_rows=[]
    # Symbols must exist before a parent view instantiates its child.
    for ident,scope in lookup.items():
        legacy.build_symbol(destination/'sch'/f'{names[ident]}.sym',scope.get('name',ident),
                            [x.get('label') for x in scope.get('Input',[])],
                            [x.get('label') for x in scope.get('Output',[])])
    for ident,scope in lookup.items():
        children=child_instances(scope,lookup)
        flat=scope_as_faux_project(scope,children)
        source=destination/'docs'/f'scope_{slug(ident)}_expanded_ports.cv'
        source.write_text(json.dumps(flat,indent=2))
        local=parse_cv(source)
        pin_inputs=[x.get('label') for x in scope.get('Input',[])]
        pin_outputs=[x.get('label') for x in scope.get('Output',[])]
        legacy.build_symbol(destination/'sch'/f'{names[ident]}.sym',scope.get('name',ident),pin_inputs,pin_outputs)
        parts,aliases=get_parts(local,config)
        extras=dict(local.net_names)
        if repeaters_on:
            parts,buffer_report=insert_repeaters(parts,local.outputs.values(),max_fanout,extras)
            parts=order_parts(parts,local.inputs)
            buffer_rows.extend([{'scope':ident,**x} for x in buffer_report])
        # Resolve faux child-port names to their actual parent nets.
        fixednames=dict(local.net_names)
        for port,net in local.outputs.items():
            if net in local.inputs and port in pin_outputs:fixednames[net]=port
        links=[]
        for child in children:
            tag=f'child_{child["index"]}'
            input_labels=[fixednames[local.outputs[f'{tag}_in_{i}']] for i in range(len(child['input_names']))]
            inverted_inputs={name:net for net,name in local.inputs.items()}
            output_labels=[fixednames[inverted_inputs[f'{tag}_out_{i}']] for i in range(len(child['output_names']))]
            links.append({**child,'symbol':names[child['id']],
                          'input_net_labels':input_labels,'output_net_labels':output_labels})
        create_schematic(local,parts,aliases,pinmaps,config,destination/'sch',names[ident],mapping,extras,
                         port_inputs=pin_inputs,port_outputs=pin_outputs,child_symbols=links)
        records.append({'scope_id':ident,'symbol':names[ident]+'.sym','schematic':names[ident]+'.sch',
            'children':len(children),'inputs':pin_inputs,'outputs':pin_outputs})
    (destination/'docs/hierarchy_views.json').write_text(json.dumps(records,indent=2)+'\n')
    return buffer_rows


def _build_project_unstaged(cv: str|Path, cell_paths, out:str|Path, config:dict, overwrite=False, zip_project=True):
    c=parse_cv(cv)
    steps=config.get('steps') or {}
    if not isinstance(steps,dict):raise CircuitError('steps must be an object')
    make_tb=bool(steps.get('testbench',True))
    check_ref=bool(steps.get('reference_check',True))
    check_equiv=bool(steps.get('formal_equivalence',True))
    make_zip=bool(steps.get('package',zip_project)) and zip_project
    process=resolved_process(config)
    liberty_files=config.get('liberty_libraries',[]) or []
    lef_files=config.get('lef_libraries',[]) or []
    if isinstance(liberty_files,str):liberty_files=[x.strip() for x in liberty_files.splitlines() if x.strip()]
    if isinstance(lef_files,str):lef_files=[x.strip() for x in lef_files.splitlines() if x.strip()]
    liberty=parse_liberty(liberty_files)
    lef=parse_lef(lef_files)
    cells=discover_cells(cell_paths or [])
    parts,aliases=get_parts(c,config)
    # XNOR may be lowered when the original gate is missing AND the user did
    # not explicitly select an implementation of that type.
    if ('XnorGate' not in config.get('gate_implementations',{}) and
        any(k=='XnorGate' for k,_,_ in parts) and 'XNOR' not in cells and
        not (config.get('standard_cell_libraries') and config.get('default_standard'))):
        reduced=[];extra=-10000000
        for kind,ins,output_net in parts:
            if kind=='XnorGate':
                reduced.extend([('XorGate',ins,extra),('NotGate',[extra],output_net)]);extra-=1
            else:reduced.append((kind,ins,output_net))
        parts=reduced
    if not parts:raise CircuitError('No supported gate instances found')
    # Check for duplicate IDs; hidden collision-free intermediate nets reserved as negatives.
    all_names=c.input_pins+c.output_pins
    if len(all_names)!=len(set(all_names)):
        raise CircuitError('Input and output labels must be globally unique')
    in_buses=choose_buses(c.input_pins,config.get('buses',{}).get('inputs'))
    out_buses=choose_buses(c.output_pins,config.get('buses',{}).get('outputs'))
    root=Path(cv).resolve().parent
    refspec=config.get('reference',{'type':'netlist'})
    reference=Reference(c.input_pins,c.output_pins,refspec if (check_ref or make_tb) else {'type':'netlist'},root)
    tbconf=config.get('testbench',{})
    quick_count=int(tbconf.get('quick_vectors',128))
    full_limit=int(tbconf.get('full_max_input_bits',12))
    period=float(tbconf.get('period_ns',100))
    vdd=float(tbconf.get('vdd',process['voltage']))
    if not 1<=quick_count<=2048:raise CircuitError('quick_vectors must be 1..2048')
    if not 1<=full_limit<=16:raise CircuitError('full_max_input_bits must be 1..16')
    if not 10<=period<=100000:raise CircuitError('period_ns must be between 10 and 100000')
    if not 0.2<=vdd<=5:raise CircuitError('vdd must be between 0.2 and 5 V')
    repeater_cfg=config.get('repeaters',{})
    if not isinstance(repeater_cfg,dict):raise CircuitError('repeaters must be an object')
    repeaters_on=bool(repeater_cfg.get('enabled',False))
    max_fanout=int(repeater_cfg.get('max_fanout',4))
    if repeaters_on and not 2<=max_fanout<=32:raise CircuitError('max_fanout must be 2..32')
    modes={}
    for mode in (('quick','full') if (check_ref or make_tb) else ()): 
        if mode=='full' and len(c.input_pins)>full_limit:continue
        vectors=generate_vectors(c.input_pins,mode,quick_count,full_limit,ref=reference)
        expected=reference.generate(vectors,in_buses,out_buses,c.evaluate)
        bad=[]
        for index,(inp,outp) in enumerate(zip(vectors,expected)):
            cvout=c.evaluate(inp)
            if cvout!=outp:
                diff={name:(outp.get(name),cvout.get(name)) for name in c.output_pins if outp.get(name)!=cvout.get(name)}
                bad.append((index,inp,diff))
                if len(bad)>=3:break
        if bad and check_ref:
            raise CircuitError('CircuitVerse fails reference on '+mode+' vectors: '+json.dumps(bad,indent=2))
        if make_tb:modes[mode]={'stimulus':vectors,'expected':expected}
    project=slug(config.get('project_name') or c.name)
    out=Path(out).expanduser().resolve()
    destination=out/project/'workspace'
    if destination.exists() and not overwrite:
        raise CircuitError(f'Workspace already exists: {destination}. Enable overwrite to preserve a backup before rebuilding.')
    if destination.exists():
        stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup=destination.parent.with_name(destination.parent.name+'_backup_'+stamp)
        if backup.exists():raise CircuitError('Backup path already exists; retry with a new timestamp')
        destination.parent.rename(backup)
    for folder in ('sch','scripts','docs','devices','libraries','layout','original_uploads','simulation_results'):
        (destination/folder).mkdir(parents=True,exist_ok=True)
    (destination/'simulation_results/.gitkeep').touch();(destination/'layout/.gitkeep').touch()
    (destination/'.gitignore').write_text('simulation_results/*\n!simulation_results/.gitkeep\n**/__pycache__/\n*.raw\n*.spice\n')
    # Package local pin and label symbols beside every generated schematic.
    # Xschem may be launched directly from sch/, without reading workspace/xschemrc.
    # Keep legacy devices/ paths as well for user-supplied gate schematics.
    (destination/'sch/devices').mkdir(parents=True,exist_ok=True)
    for p in ASSETS.glob('*.sym'):
        if p.stem.startswith('TB_'):
            shutil.copy2(p,destination/'sch'/p.name)
        else:
            for folder in (destination/'sch',destination/'devices',destination/'sch/devices'):
                shutil.copy2(p,folder/p.name)
    spice_files=config.get('standard_cell_libraries',[])
    if isinstance(spice_files,str):spice_files=[x.strip() for x in spice_files.splitlines() if x.strip()]
    spice_library=read_spice_library(spice_files)
    extras=dict(c.net_names)
    buffer_report=[]
    strategy=repeater_cfg.get('strategy','fanout')
    if strategy not in ('fanout','capacitance','timing'):raise CircuitError('Repeater strategy must be fanout, capacitance, or timing')
    estimated_wire_pf=float(repeater_cfg.get('wire_cap_pf',0))
    external_load_pf=float(repeater_cfg.get('output_load_pf',0))
    if min(estimated_wire_pf,external_load_pf)<0:raise CircuitError('Estimated capacitance must be nonnegative')
    if repeaters_on:
        if strategy in ('timing','capacitance'):
            # Resolve the real pin order (including custom or standard Buffer)
            # before doing load and delay calculations.
            kinds = {kind for kind, _, _ in parts} | {'Buffer'}
            draft_parts = [(kind, [], -500000-i) for i, kind in enumerate(sorted(kinds))]
            _, _, _, draft_manifest = validate_gate_sources(
                draft_parts, config, process, cells, spice_library, destination/'sch')
            draft_mapping = {kind: info['cell'] for kind, info in draft_manifest.items()}
            if strategy == 'timing':
                parts, buffer_report = insert_timing_repeaters(
                    parts, c.outputs.values(), max_fanout, extras,
                    draft_mapping, draft_manifest, liberty['cells'],
                    estimated_wire_pf, external_load_pf,
                    input_slew_ns=float(repeater_cfg.get('input_slew_ns', .05)),
                    min_gain_ns=float(repeater_cfg.get('min_gain_ns', .02)))
            else:
                # Legacy capacitance mode retained for saved profiles.
                parts, buffer_report = insert_capacitance_repeaters(
                    parts, c.outputs.values(), max_fanout, extras,
                    draft_mapping, draft_manifest, liberty['cells'],
                    estimated_wire_pf, external_load_pf)
        else:
            parts, buffer_report = insert_repeaters(parts, c.outputs.values(), max_fanout, extras)
            parts = order_parts(parts, c.inputs)
    proof=prove_parts(c,parts,aliases) if check_equiv else {'status':'NOT_RUN','reason':'Formal equivalence step skipped by user'}
    if proof['status']=='FAIL':raise CircuitError('Formal gate-level equivalence failed: '+', '.join(proof['mismatched_outputs']))
    needed={k for k,_,_ in parts}
    pinmaps=normalize_cells(cells,needed,config,destination/'sch',process)
    mappings,std_pinmaps,used_libs,manifest=validate_gate_sources(
        parts,config,process,cells,spice_library,destination/'sch')
    pinmaps.update(std_pinmaps)
    kind_cells={k:meta['cell'] for k,meta in manifest.items()}
    load_report=build_load_report(parts,c,kind_cells,liberty['cells'],external_load_pf,estimated_wire_pf)
    path_report=prelayout_paths(parts,c,kind_cells,liberty['cells'],load_report)
    # Custom per-gate pin declarations override the library defaults.
    for kind,stem in mappings.items():
        settings=map_config_for(kind,config,process)
        if settings['source']=='custom' and (settings.get('pins') or config.get('cell_pins',{}).get(stem)):
            pinmaps[stem]['spec']={**settings.get('pins',{}),**config.get('cell_pins',{}).get(stem,{})}
    for group in (liberty_files+lef_files):
        p=Path(group).resolve();target=destination/'libraries'/p.name
        if not target.exists():shutil.copy2(p,target)
    included=[]
    for p in sorted(used_libs):
        dst=destination/'libraries'/p.name
        if dst.exists():raise CircuitError(f'Two SPICE libraries share a filename: {p.name}')
        shutil.copy2(p,dst);included.append(dst.name)
    module=f'{project}_custom'
    symbol_pins=legacy.build_symbol(destination/'sch'/f'{module}.sym',c.name,c.input_pins,c.output_pins)
    if getattr(c,'hierarchy',None):
        # Keep one hierarchy-aware top symbol and one gate-level flattened proof model.
        hierarchy_buffers=generate_hierarchy(cv,project,destination,pinmaps,config,mappings,repeaters_on,max_fanout)
        (destination/'docs/hierarchy.json').write_text(json.dumps(c.hierarchy,indent=2)+'\n')
        (destination/'docs/hierarchy_buffer_report.json').write_text(json.dumps(hierarchy_buffers,indent=2)+'\n')
    else:
        create_schematic(c,parts,aliases,pinmaps,config,destination/'sch',module,mappings,extras)
    # Read the saved Xschem pin stubs back and check their logical network.
    # This catches accidental gate mapping/wire-label mistakes in the exported
    # schematic. Nested designs are separately checked as a flattened DAG;
    # see hierarchy proof limitation in the generated report.
    if not check_equiv:
        readback={'status':'NOT_RUN','reason':'Formal equivalence step skipped by user'}
    elif not getattr(c, 'hierarchy', None):
        readback = prove_exported_schematic(c, destination/'sch'/f'{module}.sch',
                                            parts, mappings, pinmaps)
    else:
        readback = prove_exported_hierarchy(c, destination, mappings, pinmaps)
    proof = {'source_vs_lowering':proof, 'exported_schematic':readback,
             'status': 'FAIL' if 'FAIL' in (proof['status'],readback['status']) else
                       'INCONCLUSIVE' if 'INCONCLUSIVE' in (proof['status'],readback['status']) else
                       'NOT_RUN' if not check_equiv else 'PARTIAL' if readback['status']=='NOT_RUN' else 'PASS'}
    if proof['status']=='FAIL':
        raise CircuitError('Generated Xschem schematic failed Boolean equivalence; export was not accepted')
    simmeta={}
    for mode,data in modes.items():
        info=testbench(destination/'sch',module,symbol_pins,c.input_pins,c.output_pins,data['stimulus'],mode,period,vdd,included)
        simmeta[mode]=info
        with (destination/'docs'/info['vector_file']).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=['case']+c.input_pins+c.output_pins)
            writer.writeheader()
            for idx,(inputs,outputs) in enumerate(zip(data['stimulus'],data['expected'])):
                writer.writerow({'case':idx,**inputs,**outputs})
    (destination/'docs/sim_modes.json').write_text(json.dumps(simmeta,indent=2)+'\n')
    (destination/'docs/formal_equivalence.json').write_text(json.dumps(proof,indent=2)+'\n')
    (destination/'docs/liberty_catalog.json').write_text(json.dumps(liberty,indent=2)+'\n')
    (destination/'docs/lef_catalog.json').write_text(json.dumps(lef,indent=2)+'\n')
    (destination/'docs/load_analysis.json').write_text(json.dumps(load_report,indent=2)+'\n')
    (destination/'docs/timing_analysis.json').write_text(json.dumps(path_report,indent=2)+'\n')
    # SVG critical-path/fanout visualization: an engineering report, not physical layout.
    make_analysis_svg(c,parts,kind_cells,load_report,path_report,destination/'docs/logic_analysis.svg')
    (destination/'docs/config.json').write_text(json.dumps(config,indent=2)+'\n')
    (destination/'docs/process.json').write_text(json.dumps(process,indent=2)+'\n')
    (destination/'docs/cell_mapping.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (destination/'docs/buffer_report.json').write_text(json.dumps({
        'enabled':repeaters_on,'max_fanout':max_fanout,'inserted':len(buffer_report),
        'strategy':strategy,'buffer_cell':manifest.get('Buffer',{}),'method':'Liberty timing-guided pre-layout heuristic, not physical STA' if strategy=='timing' else ('pre-layout library load screening (not physical STA)' if strategy=='capacitance' else 'gate-input fanout proxy, not physical cap or STA'),
        'branches':buffer_report},indent=2)+'\n')
    (destination/'docs/cv_audit.json').write_text(json.dumps({
        'circuit':c.name,'source':c.source.name,'gate_count':len(c.gates),'lowered_gate_count':len(parts),
        'input_pins':c.input_pins,'output_pins':c.output_pins,
        'input_buses':in_buses,'output_buses':out_buses,
        'reference_type':reference.kind,'independent_reference':reference.kind!='netlist',
        'modes':{name:len(data['stimulus']) for name,data in modes.items()},
        'max_logic_depth':max(g.depth for g in c.gates),
        'note':('NO INDEPENDENT FUNCTIONAL PROOF; expected values from CV netlist only'
                if reference.kind=='netlist' else 'CV outputs matched independent configured reference for sampled vectors')},indent=2)+'\n')
    with (destination/'docs/netlist.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['gate_type','output','inputs','depth'])
        for gate in c.gates:writer.writerow([gate.kind,c.net_names[gate.output],';'.join(c.net_names[n] for n in gate.inputs),gate.depth])
    shutil.copy2(c.source,destination/'original_uploads'/c.source.name)
    for name,pair in cells.items():
        for ext,p in pair.items():
            orig=destination/'original_uploads'/p.name
            if not orig.exists():shutil.copy2(p,orig)
    if reference.kind in ('verilog','truth_table'):
        p=reference._path('file');shutil.copy2(p,destination/'original_uploads'/p.name)
    shutil.copy2(ASSETS/'setup_libraries.py',destination/'scripts/setup_libraries.py')
    shutil.copy2(ASSETS/'configure_models.py',destination/'scripts/configure_models.py')
    shutil.copy2(ROOT/'assets/run_generic_simulation.sh',destination/'scripts/run_simulation.sh')
    shutil.copy2(ROOT/'assets/verify_generic_waveforms.py',destination/'scripts/verify_waveforms.py')
    (destination/'scripts/verify_workspace.py').write_text(WORKSPACE_VERIFY)
    for p in (destination/'scripts').iterdir():p.chmod(0o755)
    (destination/'README.md').write_text(generate_readme(c,module,modes,reference.kind,project,process,manifest,
                                    repeaters_on,len(buffer_report),included,strategy,proof['status']))
    if not make_tb or not check_ref or not check_equiv:
        with (destination/'README.md').open('a') as doc:
            doc.write('\n## Steps deliberately skipped\n\n')
            if not make_tb:doc.write('- **Testbench generation** was skipped. No transistor-level testbench or waveform is claimed. Use LogicForge Studio > Steps > Add testbench later.\n')
            if not check_ref:doc.write('- **Independent reference check** was skipped. No claim of functional correctness against a separate specification.\n')
            if not check_equiv:doc.write('- **Exported schematic equivalence** was skipped. The Xschem conversion has not been proven logically equivalent.\n')
            doc.write('\nYou can inspect the `.sch` and `.sym` files and run individual verification steps later, without recreating the whole workspace.\n')

    if make_zip:
        zip_path=out/f'{project}_Workspace.zip'
        with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for f in sorted(destination.rglob('*')):
                if f.is_file():z.write(f,f.relative_to(out))
    else:zip_path=None
    return {'workspace':str(destination),'zip':str(zip_path) if zip_path else None,
            'reference':reference.kind,'independently_verified':reference.kind!='netlist',
            'vector_counts':{name:len(v['stimulus']) for name,v in modes.items()},
            'gate_count':len(c.gates),'lowered_instances':len(parts),
            'cell_count':len(cells),'input_pins':c.input_pins,'output_pins':c.output_pins,
            'process':process['id'],'repeater_count':len(buffer_report),'gate_mapping':manifest,
            'formal_equivalence':proof,'analysis':{'max_path_ns':path_report['maximum_arrival_ns'],
              'cap_violations':len(load_report['violations']),
              'critical_outputs':path_report.get('critical_outputs',[]),
              'critical_path': [extras.get(int(x),x) if str(x).lstrip('-').isdigit() else str(x) for x in path_report.get('critical_path_nets',[])],
              'worst_loads':sorted(([{'net':extras.get(int(n),n),**info} for n,info in load_report['loads'].items() if str(n).lstrip('-').isdigit()]),
                                   key=lambda x:x['estimated_cap_pf'],reverse=True)[:10]},
            'steps':{'schematic':True,'reference_check':check_ref,'testbench':make_tb,'formal_equivalence':check_equiv,'package':make_zip},
            'hierarchy_scopes':len(c.hierarchy['scopes']) if getattr(c,'hierarchy',None) else 1}


def build_project(cv: str|Path, cell_paths, out:str|Path, config:dict, overwrite=False, zip_project=True):
    """Build in a temporary directory; publish only after every check passes.

    An invalid CV, missing cell, or failed equivalence check must not wipe out
    the user's existing work. Existing projects are backed up just before
    replacement, not when conversion starts.
    """
    import tempfile
    source_circuit=parse_cv(cv)
    project=slug(config.get('project_name') or source_circuit.name)
    destination_root=Path(out).expanduser().resolve()
    project_folder=destination_root/project
    if project_folder.exists() and not overwrite:
        raise CircuitError(f'Project already exists: {project_folder}. Enable overwrite to keep a timestamped backup.')
    destination_root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f'.{project}_staging_',dir=destination_root) as scratch:
        stage_root=Path(scratch)
        result=_build_project_unstaged(cv,cell_paths,stage_root,config,
                                       overwrite=False,zip_project=zip_project)
        generated=stage_root/project
        if not (generated/'workspace').is_dir():
            raise CircuitError('Workspace staging did not produce the requested project')
        backup=None
        if project_folder.exists():
            stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            backup=destination_root/f'{project}_backup_{stamp}'
            if backup.exists():raise CircuitError(f'Backup directory already exists: {backup}')
            project_folder.rename(backup)
        try:
            generated.rename(project_folder)
        except Exception:
            if backup is not None and not project_folder.exists():backup.rename(project_folder)
            raise
        staged_zip=Path(result['zip']) if result.get('zip') else None
        if staged_zip:
            final_zip=destination_root/staged_zip.name
            # The ZIP was finalized under the staging tree; publish atomically.
            os.replace(staged_zip,final_zip)
            result['zip']=str(final_zip)
        result['workspace']=str(project_folder/'workspace')
        return result


def make_analysis_svg(c,parts,kind_cells,load_report,path_report,path):
    """Small, readable static logic-level and fanout heatmap; not a layout."""
    from xml.sax.saxutils import escape
    counts=collections.Counter()
    depths={n:0 for n in c.inputs}
    for kind,inputs,out in parts:
        counts.update(inputs);depths[out]=1+max(depths.get(i,0) for i in inputs)
    stages=collections.Counter(depths[o] for _,_,o in parts)
    width=960;maxstage=max(stages,default=1);height=290+len(c.output_pins)*22
    xscale=810/max(1,maxstage)
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Logic depth and output fanout overview">',
         '<rect width="100%" height="100%" fill="#f9fafb"/>',
         '<text x="50" y="40" font-size="24" fill="#17202b" font-family="sans-serif">Logic overview</text>',
         '<text x="50" y="62" font-size="12" fill="#4b5563" font-family="sans-serif">Gate count by logic level • placement and wire lengths not represented</text>']
    for level in range(1,maxstage+1):
        x=65+(level-1)*xscale;count=stages[level];bar=min(190,14*count)
        svg.append(f'<rect x="{x:.1f}" y="{250-bar}" width="{min(40,xscale-7):.1f}" height="{bar}" fill="#427e90" rx="3"/>')
        svg.append(f'<text x="{x:.1f}" y="270" font-size="11" fill="#374151">{level}</text>')
    svg.append('<text x="50" y="285" font-size="11" fill="#555">Logic level →</text>')
    for i,(label,n) in enumerate(c.outputs.items()):
        name=escape(label)
        svg.append(f'<text x="50" y="{320+i*22}" font-size="12" fill="#374151">{name}: level {depths.get(n,0)}, net fanout {counts[n]}</text>')
    svg.append('</svg>');path.write_text('\n'.join(svg))


WORKSPACE_VERIFY='''#!/usr/bin/env python3
from pathlib import Path
import json,re,sys
root=Path(__file__).resolve().parent.parent
modes=json.loads((root/'docs/sim_modes.json').read_text())
bad=[]
for p in (root/'sch').glob('*.sch'):
    for symbol in re.findall(r'^C \\{([^}]+\\.sym)\\}',p.read_text(),re.M):
        if symbol.startswith(('sky130_fd_pr/','sky130_fd_sc_','gf180mcu_fd_pr/','gf180mcu_fd_sc_','ihp-sg13g2/')):continue
        if symbol.startswith('devices/'):
            target=root/'sch'/symbol
            fallback=root/'devices'/Path(symbol).name
            if not target.exists() and not fallback.exists():bad.append(f'{p.name} missing {symbol}')
        else:
            target=root/'sch'/symbol
            if not target.exists():bad.append(f'{p.name} missing {symbol}')
for mode,spec in modes.items():
    f=root/'sch'/f"{spec['testbench']}.sch"
    if not f.is_file():bad.append(f'Missing TB {mode}')
    csvfile=root/'docs'/spec['vector_file']
    if not csvfile.is_file():bad.append(f'Missing vectors {mode}')
if bad:
    print('FAIL:',*bad,sep='\\n');sys.exit(1)
print(f'PASS: {len(modes)} testbench modes, all local symbol references resolved')
'''


def generate_readme(c,module,modes,reference_kind,project,process,manifest,
                    auto_buffers,buffer_count,libraries,buffer_strategy='fanout',proof_status='PASS'):
    gate_rows='\n'.join(f'| `{kind}` | {m["mode"]} | `{m["cell"]}` |' for kind,m in sorted(manifest.items()))
    sim_cmds='\n'.join(f'bash scripts/run_simulation.sh {mode}' for mode in modes) or '# No testbench generated — add one using Steps > Add testbench'
    verify_cmds='\n'.join(f'python3 scripts/verify_waveforms.py simulation_results/{module}_{mode}_transient.dat --mode {mode}' for mode in modes) or '# No waveforms available until a testbench is added and simulated'
    lib_items='\n'.join(f'- `{lib}`' for lib in libraries) or '- No standard-cell SPICE library included (custom cells only).'
    example='quick' if 'quick' in modes else (next(iter(modes)) if modes else None)
    is_independent=reference_kind!='netlist'
    return f"""# {project}

This is an Xschem workspace generated by **LogicForge Studio** from `{c.source.name}`. It includes editable schematics, gate symbols, stimulus testbenches, and scripts for checking their outputs. You can make edits here; keep the original CV in `original_uploads/` so it's easy to compare later.

## Start here

Use a terminal in this project's **`workspace/` directory**. Xschem, ngspice, and the selected PDK must already be installed on the machine or Docker image where you run the simulation.

**First-time setup**

```bash
python3 scripts/verify_workspace.py
python3 scripts/setup_libraries.py
python3 scripts/configure_models.py
```

If the model setup cannot find your PDK, pass its model file explicitly:

```bash
python3 scripts/configure_models.py /absolute/path/to/your_models.lib.spice
```

**Open the circuit and testbench**

```bash
xschem sch/{module}.sch
{f'xschem sch/{module}_tb_{example}.sch' if example else '# No testbench generated in this step'}
```

**Run the simulations** (the modes below are the ones actually generated for this project):

```bash
{sim_cmds}
```

**Run one simulation step at a time** (use this when you've already done part of the work):

```bash
bash scripts/run_simulation.sh {example or 'quick'} netlist    # only netlist with Xschem
bash scripts/run_simulation.sh {example or 'quick'} simulate   # only run ngspice on existing .spice
bash scripts/run_simulation.sh {example or 'quick'} verify     # only check existing waveform
```

If a testbench was not generated, add one from LogicForge Studio's **Steps & compare** page first. The runner will tell you if the chosen mode does not exist.

**Check saved waveforms without rerunning ngspice:**

```bash
{verify_cmds}
```

If a test fails, start with `simulation_results/` and the corresponding log. Don't assume it's an arithmetic bug: model includes, rail pin order, and library paths are common causes.

## What the build checked

- **Reference:** `{reference_kind}`. {'Inputs were compared against an independent expected-output reference for the generated test vectors.' if is_independent else 'No independent specification was provided. A pass means agreement with the CircuitVerse gate model, not necessarily correct functionality.'}
- **Exported schematic equivalence:** `{proof_status}`. A PASS means a BDD-based ideal-Boolean check of the serialized Xschem gate connections. It **does not prove the transistor behavior** of imported custom or standard cells.
- **CircuitVerse gates:** {len(c.gates)}. Multi-input primitives are lowered into 2-input gate instances as needed. For hierarchical CV projects, parent and child circuits have separate Xschem views.
- **Process:** `{process['id']}` ({process['label']}); stimulus supply {process['voltage']:g} V. Selecting a process here doesn't install it or verify its SPICE models.
- **Optional repeaters:** {'on' if auto_buffers else 'off'}; {buffer_count} inserted; strategy `{buffer_strategy}`. Timing mode uses characterized cell/pin tables with estimated loads. It is a pre-layout estimate, not STA or timing closure.

Full reports are in `docs/formal_equivalence.json`, `docs/cv_audit.json`, `docs/load_analysis.json`, `docs/timing_analysis.json`, and `docs/buffer_report.json`. Open `docs/logic_analysis.svg` in your browser for the stage/fanout summary.

## Cells used

| CV gate | Source | Cell |
|---|---|---|
{gate_rows}

Standard-cell SPICE files copied into `libraries/`:
{lib_items}

Custom cells require matching `.sch` and `.sym` files. For standard cells the `.sym` is generated from the supplied SPICE `.subckt` pin order. Power rails and body pins still need to match your actual PDK. Imported Liberty `.lib` and LEF `.lef` data are copied into `libraries/` when provided.

## Folders

- `sch/` — top-level schematic, reusable symbols, hierarchical child schematics, imported cells, testbenches.
- `scripts/` — preflight and simulation commands.
- `docs/` — generated vectors, configurations, logic reports and equivalence results.
- `libraries/` — imported standard-cell SPICE and optional Liberty/LEF files.
- `sch/ipin.sym`, `sch/opin.sym`, `sch/iopin.sym`, and `sch/lab_pin.sym` — local pins and net labels, bundled so Xschem can draw them even without the project library setup. `devices/` and `sch/devices/` retain compatibility copies.
- `original_uploads/` — untouched CV and cell files for reference.
- `simulation_results/` — netlists, logs and waveforms; excluded from Git by default.
- `layout/` — a place for your own physical-design files. Nothing is auto-routed yet.

## Current limitations

The exporter handles supported combinational CircuitVerse gate networks, including nested `SubCircuit` scopes with one-bit ports. It does not convert flip-flops, latches, memory, analog elements or multi-bit splitters. Generated testbench expectations come from your selected reference. Liberty/LEF timing and capacitance estimates do not know routed wire geometry, extracted RC, or timing constraints.

**In development:** sequential circuits; Magic VLSI layout generation, DRC/LVS automation, and post-layout extraction. Until those ship, use your existing physical design flow and verify the layout independently.
"""
