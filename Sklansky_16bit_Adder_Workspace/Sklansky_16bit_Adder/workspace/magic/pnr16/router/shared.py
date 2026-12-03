"""Read-only geometry interpretation and electrical audit helpers for 8-bit routing.
Magic DRC + fresh extraction are the acceptance authorities for every candidate.
"""
from __future__ import annotations
import csv, json, re, shutil, subprocess, hashlib
from pathlib import Path
from collections import defaultdict
from layout_data import read_layout,read_placement,signal_nets,boxpaint,Terminal
from spice_check import check,parse_spice
from contact_recipe import terminal_escape_layers

TOP='Sklansky_16bit_Combined'
CAND='Sklansky_16bit_Candidate'
CELLS=('AND','OR','XOR','NAND','NOR','inverter')
SIGNAL_IN=tuple(x for i in range(16) for x in ('A'+str(i),'B'+str(i)))
SIGNAL_OUT=tuple('S'+str(i) for i in range(16))+('Cout',)
EXT_IN=tuple(x for i in range(8,16) for x in ('A'+str(i),'B'+str(i)))
EXT_OUT=tuple('S'+str(i) for i in range(8,16))+('Cout',)
POWER=('VDD','GND')
ALL_FINAL_PORTS=set(SIGNAL_IN+SIGNAL_OUT+POWER)

def require(cond,msg):
    if not cond:raise ValueError(msg)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rect(x1,y1,x2,y2):
    require(x1<x2 and y1<y2,'Invalid rectangle')
    return tuple(int(x) for x in (x1,y1,x2,y2))
def square(x,y,half):return rect(x-half,y-half,x+half,y+half)
def segment(x,y,u,v,half):
    require(x==u or y==v,'Non-Manhattan wire')
    return rect(min(x,u)-half,min(y,v)-half,max(x,u)+half,max(y,v)+half)

def cells_and_nets(work):
    with (work/'placement_map.csv').open(newline='') as f:rows=list(csv.DictReader(f))
    require(len(rows)==129 and len(set(r['magic_instance'] for r in rows))==129,'Need 129 unique logical rows')
    placements=read_placement(work/(TOP+'.mag'))
    cell_data={c:read_layout(work/(c+'.mag')) for c in CELLS}
    require(set(placements)=={r['magic_instance'] for r in rows},'Physical gate names differ from placement CSV')
    for r in rows:require(placements[r['magic_instance']].cell==r['cell'],'Wrong cell type: '+r['magic_instance'])
    nets=signal_nets(rows,placements,cell_data)
    lowerrows=[r for r in rows if r['origin']!='upper8']
    counts=defaultdict(list)
    for r in lowerrows:
        for pin,v in (('Y','logic_output'),('A','input_a'),('B','input_b')):
            counts[r[v]].append(pin)
    lower_done={n for n,ps in counts.items() if len(ps)>1 and ps.count('Y')==1}
    driven={n for n,t in nets.items() if len(t)>1 and sum(p.pin=='Y' for p in t)==1}
    remaining=driven-lower_done
    require(len(lower_done)==45 and len(driven)==112 and len(remaining)==67,
            f'Unexpected 16-bit graph: old={len(lower_done)}, all={len(driven)}, new={len(remaining)}')
    require('G7_0' in remaining,'Cross-block carry G7_0 must be routed')
    return rows,placements,cell_data,nets,lower_done,remaining

def top_signature(spice):
    lines=[]
    for raw in spice.read_text(errors='replace').splitlines():
        ln=raw.strip()
        if not ln or ln.startswith(('*',';')):continue
        if ln.startswith('+') and lines:lines[-1]+=' '+ln[1:].strip()
        else:lines.append(ln)
    for line in lines:
        b=line.split()
        if len(b)>=3 and b[0].lower()=='.subckt' and b[1].lower() in (TOP.lower(),CAND.lower()):
            return [n.lower() for n in b[2:] if '=' not in n and not n.lower().startswith('params:')]
    return None

def top_ports(mag):
    out={};prev=None
    for line in mag.read_text().splitlines():
        b=line.split()
        if b and b[0]=='rlabel':prev=(b[-1],b[1])
        elif b and b[0]=='port' and prev:
            require(prev[0] not in out,'Duplicate physical port '+prev[0])
            out[prev[0]]=prev[1]
            prev=None
        elif b and b[0]!='port':prev=None
    return out

def magic(work,tcl,log,rc,timeout):
    exe=shutil.which('magic');require(exe is not None,'Magic not installed')
    try:
        p=subprocess.run([exe,'-dnull','-noconsole','-rcfile',str(rc)],input=tcl,
                          text=True,cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
        log.write_text(p.stdout)
        return p.returncode
    except subprocess.TimeoutExpired as ex:
        log.write_text('TIMEOUT '+repr(ex)+'\n');return 124

def fresh(work,cell,tag,rc,timeout):
    tcl='\n'.join([f'load {cell}','select top cell','expand','drc style drc(full)','box values -500um -200um 8200um 2900um','drc check','drc catchup',
                    'set e [drc list count total]','puts "FULL_DRC: $e"',
                    'if {$e == 0} { extract all; ext2spice lvs;',
                    f'ext2spice -o {tag}.spice;', 'puts "FRESH_EXTRACTED" }',
                    'quit -noprompt',''])
    log=work/(tag+'.log');code=magic(work,tcl,log,rc,timeout)
    s=log.read_text(errors='replace');m=re.findall(r'FULL_DRC:\s*(\d+)',s)
    return {'exit':code,'drc':int(m[-1]) if m else None,'extracted':'FRESH_EXTRACTED' in s,
            'spice':work/(tag+'.spice'),'ext':work/(cell+'.ext'),'log':str(log)}

def metal_supply_connections(ext, rows):
    """Find physical supply ties from Magic's top-level connectivity records.

    ext2spice also merges child substrate nodes, which can make a gate's GND
    look connected even when its Metal1 pin has no strap to the chip rail.
    Keep this audit in the top cell and skip substrate edges explicitly.
    """
    parents = {}

    def root(node):
        while node in parents:
            node = parents[node]
        return node

    records = ext.read_text().splitlines()
    substrates = {'VSUBS', 'VSUB'}
    substrates.update(line.split('"')[1] for line in records
                      if line.startswith('substrate "'))
    for line in records:
        if not line.startswith(('merge "', 'equiv "')):
            continue
        _, left, _, right, _ = line.split('"', 4)
        if left.rsplit('/', 1)[-1] in substrates or right.rsplit('/', 1)[-1] in substrates:
            continue
        lhs, rhs = root(left), root(right)
        if lhs != rhs:
            parents[lhs] = rhs

    return {f'{row["magic_instance"]}/{supply}' for row in rows for supply in POWER
            if root(f'{row["magic_instance"]}/{supply}') == root(supply)}

def electrical(work,spice,rows,committed,needed_ports,expect_power,mag_file=None):
    issues=[]
    signal=check(spice,rows,committed,external_ports=needed_ports)
    if not signal['passed']:
        issues.append({'signal':{k:signal[k][:3] for k in ('shorts','opens','missing','power_shorts')}})
    physical,missing=parse_spice(spice,{r['magic_instance'].lower() for r in rows})
    if missing:issues.append({'missing_instances':missing[:4]})
    for row in rows:
        for supply in POWER:
            k=(row['magic_instance'].lower(),supply.lower())
            if row['origin']!='upper8' or (row['magic_instance'],supply) in expect_power:
                if physical.get(k)!=supply.lower():
                    issues.append({'power_pin':k,'got':physical.get(k)})
                    if len(issues)>8:break
    for key,node in physical.items():
        if key[1] in ('a','b','y') and node in ('vdd','gnd'):
            issues.append({'supply_to_signal_short':key,'node':node})
    supply_v={v for (inst,pin),v in physical.items() if pin=='vdd'}
    supply_g={v for (inst,pin),v in physical.items() if pin=='gnd'}
    if supply_v& supply_g:issues.append({'vdd_ground_short':sorted(supply_v&supply_g)})
    actual=top_signature(spice)
    if actual is None or len(actual)!=len(set(actual)) or set(actual)!=set(p.lower() for p in needed_ports):
        issues.append({'extracted_ports':actual,'expected':sorted(needed_ports)})
    physical_ports=top_ports(mag_file if mag_file is not None else work/(TOP+'.mag'))
    if set(physical_ports)!=set(needed_ports):issues.append({'Magic_ports':sorted(physical_ports),'expected':sorted(needed_ports)})
    return {'passed':not issues,'issues':issues,'signal_passed':signal['passed']}

def tcl_add_shape(lines,layer,r):lines.extend(boxpaint(r,layer))

def route_m2m3(net,points,bx,shift=0,port=None,port_index=None,pad_y=None):
    """Old DRC-verified Magic layer recipes generalized to arbitrary endpoints."""
    tcl=[f'load {TOP}','select top cell',f'puts "CONNECT {net}"']
    drawn=defaultdict(list)
    def p(layer,r):drawn[layer].append(r);tcl_add_shape(tcl,layer,r)
    ys=[]
    for term in points:
        y=term.y+shift;ys.append(y)
        for layer, half in terminal_escape_layers(term.layer):
            p(layer,square(term.x,term.y,half))
        if shift:p('metal2',segment(term.x,term.y,term.x,y,10))
        p('metal2',segment(term.x,y,bx,y,10))
        p('metal2',square(bx,y,27));p('via2',square(bx,y,20))
        p('metal3',square(bx,y,27))
    if port is not None:
        y=pad_y if pad_y is not None else (min(ys)+max(ys))//2
        ys.append(y)
    p('metal3',segment(bx,min(ys),bx,max(ys),15))
    if port:
        p('metal3',square(bx,y,65))
        tcl.extend(boxpaint(square(bx,y,10),'metal3')[:-1])
        tcl.extend([f'label {port} center metal3',f'port {port} make {port_index} {"w" if port in SIGNAL_IN else "n"}',
                    f'port {port} class {"input" if port in SIGNAL_IN else "output"}',
                    f'port {port} use signal'])
    tcl.extend([f'save {CAND}',f'puts "CANDIDATE_SAVED {net}"','quit -noprompt',''])
    return '\n'.join(tcl),drawn

def route_m4_overpass(net,points,bx):
    """Fallback: lift terminal pads to M4, route one shared M4 tree.

    This is only a geometric proposal, NOT evidence of DRC/LVS validity.
    All generated candidates must pass fresh full Magic DRC and extracted
    connectivity before a checkpoint is committed.
    """
    tcl=[f'load {TOP}','select top cell',f'puts "CONNECT_M4 {net}"']
    drawn=defaultdict(list)
    def p(layer,r):
        drawn[layer].append(r)
        tcl_add_shape(tcl,layer,r)
    ys=[]
    for term in points:
        ys.append(term.y)
        for layer,half in terminal_escape_layers(term.layer):
            p(layer,square(term.x,term.y,half))
        # M2 -> M3 -> M4. Generous via enclosures; the sky130A
        # DRC run remains the authority on whether these are legal.
        p('metal2',square(term.x,term.y,34))
        p('via2',square(term.x,term.y,20))
        p('metal3',square(term.x,term.y,40))
        p('via3',square(term.x,term.y,24))
        p('metal4',square(term.x,term.y,55))
        p('metal4',segment(term.x,term.y,bx,term.y,40))
    p('metal4',segment(bx,min(ys),bx,max(ys),40))
    tcl.extend([f'save {CAND}',f'puts "M4_CANDIDATE_SAVED {net}"','quit -noprompt',''])
    return '\n'.join(tcl),drawn


def route_m5_overpass(net, points, bx):
    """High-layer escape for congested, long signal nets.

    Metal5 crosses existing M2/M3/M4 conductors without joining them.
    The terminal via4 stacks are constructed using the same conservative
    Via4 and M4/M5 pad sizes as the existing power-link routine.  This is
    only a *candidate*: Magic full DRC and extracted-connectivity audits
    are mandatory before it can be committed.  No assumptions about
    via4 legalization or other-net clearance are made here.
    """
    tcl = [f'load {TOP}', 'select top cell', f'puts "CONNECT_M5 {net}"']
    drawn = defaultdict(list)

    def p(layer, shape):
        drawn[layer].append(shape)
        tcl_add_shape(tcl, layer, shape)

    ys = []
    for term in points:
        x, y = term.x, term.y
        ys.append(y)
        for layer, half in terminal_escape_layers(term.layer):
            p(layer, square(x, y, half))
        # Existing top-level power via4 recipe: via4 half 55,
        # metal4 half 145, metal5 half 155 (all 0.01-um units).
        for layer, half in (
            ('metal2', 34), ('via2', 20),
            ('metal3', 40), ('via3', 24),
            ('metal4', 145), ('via4', 60), ('metal5', 155),
        ):
            p(layer, square(x, y, half))
        p('metal5', segment(x, y, bx, y, 115))
    p('metal5', segment(bx, min(ys), bx, max(ys), 115))
    tcl.extend([f'save {CAND}', f'puts "M5_CANDIDATE_SAVED {net}"', 'quit -noprompt', ''])
    return '\n'.join(tcl), drawn


def static_overlap_with_terminal_access(new, old, points, margin=30,
                                        layers=('metal2', 'metal3')):
    """Detect same-layer route conflicts; allow a tiny existing terminal tap.

    A pre-routed lower-block output can already have Metal2 at its pin.
    Treating *every* overlap there as a hard obstacle prevents extending
    that same logical net.  Only terminal-centered M2 PAD rectangles of
    <=0.68um width receive this exception; route segments and all higher
    layers remain guarded.  Any accidental short still fails Magic's
    extracted-connectivity audit and is NEVER committed.
    """
    m2_pads = set()
    for term in points:
        for half in (28, 34):
            m2_pads.add(square(term.x, term.y, half))
    for layer in layers:
        for a in new.get(layer, ()):
            for b in old.get(layer, ()):
                if (a[0] < b[2] + margin and b[0] < a[2] + margin and
                        a[1] < b[3] + margin and b[1] < a[3] + margin):
                    if layer == 'metal2' and a in m2_pads:
                        continue
                    return True
    return False


def static_overlap(new,old,margin=30,layers=('metal2','metal3')):
    for layer in layers:
        for a in new.get(layer,[]):
            for b in old.get(layer,[]):
                if a[0]<b[2]+margin and b[0]<a[2]+margin and a[1]<b[3]+margin and b[1]<a[3]+margin:
                    return True
    return False
