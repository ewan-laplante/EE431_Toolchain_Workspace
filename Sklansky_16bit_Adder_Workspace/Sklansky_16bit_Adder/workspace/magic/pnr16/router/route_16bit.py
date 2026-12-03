#!/usr/bin/env python3
"""End-to-end, rollback-safe eight-bit Magic physical router.

Takes the seed created by placer/place_extension.py. Does NOT reroute the
existing 22-gate lower layout. Routes 28 new driven connections, 14 upper
signal ports, ties two supplies to existing lower rails, then 64 upper power
taps. Every accepted candidate is separately DRC checked and extracted.
This program fails closed; it NEVER declares LVS success.
"""
from __future__ import annotations
import argparse,collections,datetime,hashlib,itertools,json,re,shutil,sys
from pathlib import Path
from dataclasses import dataclass
from layout_data import read_layout, read_placement, signal_nets, boxpaint
from spice_check import check,parse_spice
from power_maze import maze_variants, build_maze_power_tcl
from shared import (TOP,CAND,CELLS,SIGNAL_IN,SIGNAL_OUT,EXT_IN,EXT_OUT,POWER,
                    ALL_FINAL_PORTS,require,sha,rect,square,segment,cells_and_nets,
                    top_signature,top_ports,magic,fresh,electrical,metal_supply_connections,tcl_add_shape,
                    route_m2m3,route_m4_overpass,route_m5_overpass,static_overlap,
                    static_overlap_with_terminal_access)

HERE=Path(__file__).resolve().parent
RC=Path('/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc')
BASE_PORTS=set([x for i in range(8) for x in ('A'+str(i),'B'+str(i))]+[f'S{i}' for i in range(8)]+['VDD','GND'])
BUSES={'VDD':400000,'GND':680000}
PWR_Y={'VDD':200000,'GND':220000}

@dataclass(frozen=True)
class Attempt:
    bx:int
    dy:int

def internal_opts(points):
    mid=round((min(t.x for t in points)+max(t.x for t in points))/2000)*1000
    for radius in [0,*[s*k for k in range(1,65) for s in (1,-1)]]:
        for shift in (0,300,-300,600,-600,1100,-1100,1600,-1600):
            yield Attempt(mid+radius*500,shift)

def reserve_unrouted_terminal_access(nets, remaining, committed, current, include_io=True):
    """Guard the future signal-terminal escape region on M2 and M3.

    This operates on the *candidate* geometry and does not replace Magic DRC,
    full extraction, or final Netgen LVS.  Candidate segments that pass close
    to terminals of a DIFFERENT uncommitted net are rejected before Magic.
    """
    pending = set(remaining) - set(committed) - {current}
    if include_io:
        pending.update(EXT_IN)
        pending.update(EXT_OUT)
    reserved = []
    for net in sorted(pending):
        for t in nets[net]:
            reserved.append((net, t.inst, t.pin, t.x, t.y))
    return reserved


def reserved_terminal_collision(shapes, reserved, margin=30):
    """Return first endangered terminal or None.

    Pads are sized using the terminal via escape recipe; a future terminal
    must remain reachable at least through M2/M3. M4 crossing above an
    unrouted terminal is not itself a terminal-access violation.
    """
    clearance = {'metal2': 28 + margin, 'metal3': 40 + margin}
    for layer, half in clearance.items():
        for x1, y1, x2, y2 in shapes.get(layer, ()):
            for net, inst, pin, tx, ty in reserved:
                if x1 < tx + half and tx - half < x2 and y1 < ty + half and ty - half < y2:
                    return {'net': net, 'terminal': f'{inst}/{pin}', 'layer': layer}
    return None


def route_order(nets, remaining, state):
    """Prioritize a blocked net on replay; keep unrelated cross-block nets last."""
    pending = [n for n in signal_order(nets, remaining)
               if n in remaining and n not in state['routed_internal']]
    priority = [n for n in state.get('priority_nets', ()) if n in pending]
    return priority + [n for n in pending if n not in priority]


def geometric_route_available(net, points, old, reserved, mode):
    """First geometrically viable route; Magic must still validate it.

    All cross-block nets are collision-checked: exempting P3_0/G3_0 long
    M2 wires caused extraction failures from shorts to unrelated nets.
    Only terminal M2 pads may overlap an existing conductor, and the
    extracted electrical audit still rejects shorts there.
    """
    seen = set()
    for cand in internal_opts(points):
        if mode != 'm2m3':
            if cand.bx in seen:
                continue
            seen.add(cand.bx)
        if mode == 'm2m3':
            _, shapes = route_m2m3(net, points, cand.bx, cand.dy)
            layers = ('metal2','metal3')
        elif mode == 'm4':
            _, shapes = route_m4_overpass(net, points, cand.bx)
            layers = ('metal2','metal3','metal4')
        elif mode == 'm5':
            _, shapes = route_m5_overpass(net, points, cand.bx)
            layers = ('metal2','metal3','metal4','metal5')
        else:
            raise ValueError('Unknown route mode: ' + mode)
        if static_overlap_with_terminal_access(shapes, old, points, layers=layers):
            continue
        if reserved_terminal_collision(shapes, reserved):
            continue
        result = {'trunk_um': cand.bx / 100}
        if mode == 'm2m3':
            result['shift_um'] = cand.dy / 100
        return result
    return None


def choose_conflict_rewind(work, state, nets, remaining, blocked, depth):
    """Find a verified-prefix checkpoint where the blocked net can be tried.

    Prefer the most recent checkpoint allowing ordinary M2/M3 geometry; if
    none exists within the bounded window, fall back to the most recent
    checkpoint allowing the M4 overpass.  This is a planning heuristic, not
    a promise that DRC or extraction will accept the candidate.  Actual
    rewind_internal() independently audits the checkpoint before committing.
    """
    current = len(state['routed_internal'])
    if current <= 1 or depth < 1 or blocked not in nets:
        return None, {'reason': 'No eligible checkpoint range'}
    checkpoints = work / 'checkpoints'
    most_recent_m4 = None
    most_recent_m5 = None
    examined = []
    for count in range(current - 1, max(1, current - depth) - 1, -1):
        expected = checkpoints / f'internal_{count:02d}_{state["routed_internal"][count-1]}.mag'
        if not expected.is_file():
            examined.append({'count': count, 'reason': 'checkpoint unavailable'})
            continue
        old = read_layout(expected)[1]
        reserved = reserve_unrouted_terminal_access(
            nets, remaining, state['routed_internal'][:count], blocked)
        m2 = geometric_route_available(blocked, nets[blocked], old, reserved, 'm2m3')
        if m2 is not None:
            return count, {'mode':'metal2/metal3', 'candidate':m2,
                           'examined':examined, 'checkpoint':expected.name}
        m4 = geometric_route_available(blocked, nets[blocked], old, reserved, 'm4')
        if m4 is not None and most_recent_m4 is None:
            most_recent_m4 = (count, {'mode':'metal4', 'candidate':m4,
                                       'checkpoint':expected.name})
        m5 = geometric_route_available(blocked, nets[blocked], old, reserved, 'm5')
        if m5 is not None and most_recent_m5 is None:
            most_recent_m5 = (count, {'mode':'metal5', 'candidate':m5,
                                       'checkpoint':expected.name})
        examined.append({'count':count, 'm2_available':False,
                         'm4_available':m4 is not None, 'm5_available':m5 is not None})
    for candidate in (most_recent_m4, most_recent_m5):
        if candidate is not None:
            count, info = candidate
            info['examined'] = examined
            return count, info
    return None, {'reason': 'No geometrically usable checkpoint in search window',
                  'examined':examined}


def io_opts(name,points):
    if name in EXT_IN:
        i=EXT_IN.index(name)
        preferred=408000+(i//2)*500
        pady=None
    else:
        i=EXT_OUT.index(name)
        preferred=round(points[0].x/500)*500+8000
        pady=188000+(i*1800)
    for delta in (0,1500,-1500,3000,-3000,5000,-5000,8000,-8000,11000,-11000,17000,-17000):
        for shift in (0,300,-300,750,-750,1200,-1200):
            yield Attempt(preferred+delta,shift),pady

def power_anchor(work,placed,inst,supply,idx):
    gate=placed[inst]
    labels,rectangles=read_layout(work/(gate.cell+'.mag'))
    choices=labels.get(supply,[])
    require(len(choices)==1 and choices[0].layer=='metal1',f'No suitable Metal1 supply label on {inst}/{supply}')
    lab=choices[0]
    x=(lab.x1+lab.x2)//2;y=(lab.y1+lab.y2)//2
    deltas=((0,0),(0,45),(0,-45),(45,0),(-45,0),
            (85,0),(-85,0),(0,85),(0,-85),(130,0),(-130,0),
            (130,45),(-130,-45),(250,0),(-250,0),(400,0),(-400,0),
            (0,130),(0,-130),(650,0),(-650,0))
    dx,dy=deltas[idx%len(deltas)]
    for x1,y1,x2,y2 in rectangles['metal1']:
        if x1+26<=x+dx<=x2-26 and y1+26<=y+dy<=y2-26:
            return gate.world(x+dx,y+dy)
    return None

def build_power_link():
    """VDD Metal4 joins old at (980,910)um. GND Metal5 crosses over it.

    Bus geometries are deliberately outside the 4-bit gate area and below
    the extension's last x coordinate (GND at 3850um). Every shape is then
    DRC/extraction audited; no assumed legal via4 geometry is trusted.
    """
    tcl=[f'load {TOP}','select top cell','# Join the verified existing rails to the upper extension buses']
    def p(layer,r):tcl_add_shape(tcl,layer,r)
    # Existing verified 8-bit layout has VDD Metal4 at (1200,910)um and
    # GND Metal5 at (3850,935)um. Continue both rails outside the 8-bit macro.
    # Magic's full DRC and electrical audit must approve this new bridge.
    p('metal4',segment(120000,91000,120000,200000,40))
    p('metal4',segment(120000,200000,400000,200000,40))
    p('metal4',square(400000,200000,90))
    p('metal5',segment(385000,93500,385000,220000,115))
    p('metal5',segment(385000,220000,680000,220000,115))
    tcl.extend([f'save {CAND}','puts "POWER_LINK_SAVED"','quit -noprompt',''])
    return '\n'.join(tcl)

def build_power_tap(inst, supply, pt, mode='m4', track_dx=0, escape_dy=0):
    """Generate one power-tap candidate; only Magic/extraction can approve it.

    M4 uses the original direct bus path. M5 raises the source immediately
    through Via4. M5_LATE travels vertically on M4 before changing to M5,
    allowing it to pass *under* M5 signals that cross near a gate terminal.
    The M5 segments land on the GND M5 rail or VDD M4 rail (through Via4).
    Magic DRC and extracted-net verification remain mandatory.
    """
    x,y=pt;bx=BUSES[supply];by=PWR_Y[supply]
    tcl=[f'load {TOP}','select top cell',
         f'# Power tap {inst}/{supply} mode={mode} offset={track_dx}']
    def p(layer,r):tcl_add_shape(tcl,layer,r)
    p('metal1',square(x,y,28));p('via1',square(x,y,18))
    p('metal2',square(x,y,30));p('via2',square(x,y,20))
    p('metal3',square(x,y,34));p('via3',square(x,y,24))
    p('metal4',square(x,y,44))
    if mode == 'm4':
        require(track_dx==0, 'M4 tap should not include an M5 track offset')
        p('metal4',segment(x,y,bx,y,38))
        p('metal4',segment(bx,y,bx,by,40))
        p('metal4',square(bx,by,85))
    elif mode in ('m5', 'm5_late'):
        track_x=x+track_dx
        if mode == 'm5_late':
            require(escape_dy > 0, 'M5 late transition must be above the supply pin')
            via_y = y + escape_dy
            require(via_y + 155 < by - 155,
                    'M5 late transition must be below the target power bus')
        else:
            require(escape_dy == 0, 'Escape height is only valid for m5_late')
            via_y = y
        # Source-side M4 metal reaches the lifted via location without
        # touching existing M5 conductors. M4 collisions remain possible
        # and are rejected by the independent Magic extraction audit.
        if track_dx:
            p('metal4',segment(x,y,track_x,y,40))
        if via_y != y:
            p('metal4',segment(track_x,y,track_x,via_y,40))
        # Via4 and its M4/M5 enclosures use the existing corrected dimensions.
        p('metal4',square(track_x,via_y,145))
        p('via4',square(track_x,via_y,60))
        p('metal5',square(track_x,via_y,155))
        p('metal5',segment(track_x,via_y,track_x,by,115))
        if supply == 'VDD':
            # The VDD rail is Metal4, not Metal5: change layers at its
            # existing bus anchor, rather than crossing the GND M5 bus.
            p('metal5',segment(track_x,by,bx,by,115))
            p('metal5',square(bx,by,155))
            p('via4',square(bx,by,60))
            p('metal4',square(bx,by,145))
        elif supply != 'GND':
            raise ValueError('Unsupported power supply '+supply)
        # GND already has a continuous Metal5 bus at y=PWR_Y['GND'];
        # its vertical M5 tap attaches directly without adding a new via.
    else:
        raise ValueError('Unsupported power tap mode '+mode)
    tcl.extend([f'save {CAND}',f'puts "PWR_TAP_SAVED {inst}/{supply}"',
                'quit -noprompt',''])
    return '\n'.join(tcl)

def json_write(path,value):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,indent=2,sort_keys=True,default=str)+'\n');tmp.replace(path)

def new_progress(work,rows,lower,remaining):
    upper=[r for r in rows if r['origin']=='upper8']
    return {'status':'READY','created':datetime.datetime.now().isoformat(),
            'lower_preserved':54,'upper_placed':75,'lower_internal_preserved':len(lower),
            'routed_internal':[],'routed_io':[],'power_linked':False,'power_taps':[],
            'expected_new_internal':len(remaining),'expected_new_io':25,'expected_upper_supply_taps':150,
            'attempts':{},'failed':None,
            'source_sha256':{c+'.mag':sha(work/(c+'.mag')) for c in CELLS},
            'original_seed_sha256':sha(work/(TOP+'.mag')),
            'scope':'DRC/extraction routing only, not LVS'}

def signal_order(nets,remaining):
    # Route extension-only nets before the two crossing nets.
    cross={'G7_0'}
    ordered=sorted(remaining-cross,key=lambda n:(
        max(t.x for t in nets[n])-min(t.x for t in nets[n])+max(t.y for t in nets[n])-min(t.y for t in nets[n]),
        len(nets[n]),n))
    return ordered+['G7_0']

def audit_state(work,state,rows,lower,rc,timeout,tag='state',candidate=False):
    cell=CAND if candidate else TOP
    report=fresh(work,cell,tag,rc,timeout)
    if (report['exit'] or report['drc']!=0 or not report['extracted']
            or not report['spice'].is_file() or not report['ext'].is_file()):
        return False,{'failure':'Magic DRC or extraction','audit':report}
    ports=BASE_PORTS|set(state['routed_io'])
    power=set((x.split('/')[0],x.split('/')[1]) for x in state['power_taps'])
    verified=electrical(work,report['spice'],rows,
                        sorted(lower|set(state['routed_internal'])|set(SIGNAL_IN[:16])),ports,power,work/((CAND if candidate else TOP)+'.mag'))
    # INPUTS[:8] = lower A0/B0...A3/B3 prewired in the lower block;
    # further upper operand input nets are checked only after port routing.
    if state['routed_io']:
        checked=set(lower)|set(state['routed_internal'])|set(SIGNAL_IN[:16])|set(state['routed_io'])
        verified=electrical(work,report['spice'],rows,sorted(checked),ports,power,work/((CAND if candidate else TOP)+'.mag'))
    if not verified['passed']:return False,{'failure':'Extracted connectivity/port audit','detail':verified}
    expected_power=set(state['power_taps'])|{
        f'{row["magic_instance"]}/{supply}' for row in rows
        if row['origin']!='upper8' for supply in POWER}
    missing_power=expected_power-metal_supply_connections(report['ext'],rows)
    if missing_power:
        return False,{'failure':'Missing physical supply straps','taps':sorted(missing_power)}
    return True,{'drc':0,'connectivity':True,'spice_file':str(report['spice']),
                 'ext_file':str(report['ext'])}

def commit_candidate(work,state,rows,lower,rc,timeout,tag,port=None,power=None):
    trial=dict(state)
    if port:trial['routed_io']=state['routed_io']+[port]
    if power:trial['power_taps']=state['power_taps']+[power]
    ok,details=audit_state(work,trial,rows,lower,rc,timeout,tag,candidate=True)
    if ok:
        shutil.copy2(work/(CAND+'.mag'),work/(TOP+'.mag'))
        (work/'checkpoints').mkdir(exist_ok=True)
        checkpoint=work/'checkpoints'/f'{len(state["routed_internal"]):02d}_{len(trial["routed_io"]):02d}_{len(trial["power_taps"]):02d}_{re.sub("[^A-Za-z0-9_]", "_", tag)}.mag'
        shutil.copy2(work/(TOP+'.mag'),checkpoint)
    return ok,details

def internal_mode_order(points, long_threshold=140000):
    """Prefer an M5 overpass for very long spans (>1400um at this scale).

    This prevents traversing a dense lower-level routing region with an
    unbroken M2 wire. Ordinary spans still try M2/M3 and M4 first.
    """
    span = max(t.x for t in points) - min(t.x for t in points)
    return ('m5', 'm2m3', 'm4') if span >= long_threshold else ('m2m3', 'm4', 'm5')


def try_internal(work,state,rows,lower,nets,net,rc,timeout,max_attempts,remaining=None):
    points = nets[net]
    top_labels, old = read_layout(work/(TOP+'.mag'))
    ntrials = 0
    last = []
    screening = {'existing_wire':0, 'future_terminal':0, 'by_net':{}}
    guard = reserve_unrouted_terminal_access(nets, remaining or set(),
                                             state['routed_internal'], net)

    # A cross-block output from the verified lower layout already has a
    # top-level M3 conductor.  Instead of repainting its crowded gate-output
    # contact (possibly underneath unrelated M5 power), branch from that
    # existing *same-net* M3 label to the extension's input terminals.
    # No geometry is accepted without the SAME fresh Magic DRC/extraction
    # audit used by every ordinary internal route.
    driver = next((t for t in points if t.pin == 'Y'), None)
    lower_instances = {r['magic_instance'] for r in rows
                       if r['origin'] != 'upper8'}
    lower_port_labels = top_labels.get(net, ())
    if (driver is not None and driver.inst in lower_instances
            and len(lower_port_labels) == 1
            and len(points) > 1 and ntrials < max_attempts):
        label = lower_port_labels[0]
        px, py = (label.x1 + label.x2)//2, (label.y1 + label.y2)//2
        # Only reuse an actual M3 conductor.  A label in empty space is not
        # evidence of a conductive connection to the existing 8-bit block.
        source_m3 = (label.layer == 'metal3'
                     and any(a <= px <= c and b <= py <= d
                             for a,b,c,d in old.get('metal3', ())))
        if source_m3:
            from signal_maze import crossblock_signal_candidate
            sinks = [t for t in points if t != driver]
            tcl, drawn, proposal = crossblock_signal_candidate(
                old, net, sinks, (px, py))
            if tcl is None:
                last.append({'layer':'m3m4m5_maze', 'reason':'Maze planner',
                             'detail':proposal})
            else:
                hit = reserved_terminal_collision(drawn, guard)
                if hit:
                    screening['future_terminal'] += 1
                    screening['by_net'][hit['net']] = (
                        screening['by_net'].get(hit['net'], 0) + 1)
                    last.append({'layer':'m3m4m5_maze',
                                 'reason':'Reserved terminal obstruction',
                                 'detail':hit})
                else:
                    ntrials += 1
                    tag = f'sig_maze_{re.sub("[^A-Za-z0-9_]", "_", net)}_{ntrials:03d}'
                    (work/(CAND+'.mag')).unlink(missing_ok=True)
                    rc_magic = magic(work, tcl, work/(tag+'.magic.log'),
                                     rc, timeout)
                    if rc_magic or not (work/(CAND+'.mag')).is_file():
                        last.append({'index':ntrials,'layer':'m3m4m5_maze',
                                     'reason':'Magic candidate generation',
                                     'exit':rc_magic})
                    else:
                        trial = dict(state)
                        trial['routed_internal'] = state['routed_internal'] + [net]
                        ok, details = audit_state(
                            work, trial, rows, lower, rc, timeout, tag,
                            candidate=True)
                        if ok:
                            shutil.copy2(work/(CAND+'.mag'),work/(TOP+'.mag'))
                            (work/'checkpoints').mkdir(exist_ok=True)
                            shutil.copy2(
                                work/(TOP+'.mag'),
                                work/'checkpoints'/
                                f'internal_{len(trial["routed_internal"]):02d}_{net}.mag')
                            return True, {'trials':ntrials,
                                          'layer':'m3m4m5_maze',
                                          'maze':proposal,'screened':screening}
                        last.append({'index':ntrials,'layer':'m3m4m5_maze',
                                     'detail':details})

    for mode in internal_mode_order(points):
        if ntrials >= max_attempts:
            break
        seen_bx = set()
        for cand in internal_opts(points):
            if ntrials >= max_attempts:
                break
            if mode != 'm2m3':
                if cand.bx in seen_bx:
                    continue
                seen_bx.add(cand.bx)
            if mode == 'm2m3':
                tcl, shapes = route_m2m3(net,points,cand.bx,cand.dy)
                layers = ('metal2','metal3')
            elif mode == 'm4':
                tcl, shapes = route_m4_overpass(net,points,cand.bx)
                layers = ('metal2','metal3','metal4')
            else:
                tcl, shapes = route_m5_overpass(net,points,cand.bx)
                layers = ('metal2','metal3','metal4','metal5')

            # No unconditional waiver for P3_0 / G3_0: their previous
            # 70 candidate attempts produced real extracted shorts.
            if static_overlap_with_terminal_access(shapes,old,points,layers=layers):
                screening['existing_wire'] += 1
                continue
            hit = reserved_terminal_collision(shapes,guard)
            if hit:
                screening['future_terminal'] += 1
                screening['by_net'][hit['net']] = screening['by_net'].get(hit['net'],0)+1
                continue
            ntrials += 1
            tag = f'sig_{mode}_{re.sub("[^A-Za-z0-9_]", "_", net)}_{ntrials:03d}'
            (work/(CAND+'.mag')).unlink(missing_ok=True)
            rc_magic = magic(work,tcl,work/(tag+'.magic.log'),rc,timeout)
            if rc_magic or not (work/(CAND+'.mag')).is_file():
                last.append({'index':ntrials, 'layer':mode,
                             'reason':'Magic candidate generation','exit':rc_magic})
                continue
            trial = dict(state)
            trial['routed_internal'] = state['routed_internal'] + [net]
            ok,details = audit_state(work,trial,rows,lower,rc,timeout,tag,candidate=True)
            if ok:
                shutil.copy2(work/(CAND+'.mag'),work/(TOP+'.mag'))
                (work/'checkpoints').mkdir(exist_ok=True)
                shutil.copy2(work/(TOP+'.mag'),work/'checkpoints'/f'internal_{len(trial["routed_internal"]):02d}_{net}.mag')
                result={'trials':ntrials,'layer':mode,'trunk_um':cand.bx/100,
                        'screened':screening}
                if mode=='m2m3':result['shift_um']=cand.dy/100
                return True,result
            last.append({'index':ntrials,'layer':mode,'detail':details})
    return False,{'attempted':ntrials,'last':last[-3:],'screened':screening}


def rewind_internal(work,state,rows,lower,rc,timeout,to_count,priority=None):
    """Restore an audited checkpoint; archive current state before mutation.

    Only valid before I/O or power routing.  The restored checkpoint must
    independently pass Magic DRC and extracted electrical checks. A failed
    audit leaves the current live checkpoint unchanged.
    """
    current=len(state['routed_internal'])
    require(0 < to_count < current,'Rewind must target an earlier nonzero signal checkpoint')
    require(not state['routed_io'] and not state['power_linked'] and not state['power_taps'],
            'Cannot rewind signal nets after I/O or power commits')
    prior=state['routed_internal'][:to_count]
    files=list((work/'checkpoints').glob(f'internal_{to_count:02d}_*.mag'))
    require(len(files)==1, 'Expected exactly one checkpoint at index '+str(to_count))
    require(files[0].stem==f'internal_{to_count:02d}_{prior[-1]}',
            'Checkpoint identity differs from saved routing order')
    trial=dict(state)
    trial['routed_internal']=prior
    trial['routed_io']=[]
    trial['failed']=None
    (work/(CAND+'.mag')).unlink(missing_ok=True)
    shutil.copy2(files[0],work/(CAND+'.mag'))
    ok,details=audit_state(work,trial,rows,lower,rc,timeout,
                           f'rewind_audit_{to_count:02d}',candidate=True)
    require(ok,'Rewind checkpoint failed fresh Magic audit: '+repr(details))

    attempts={k:v for k,v in state['attempts'].items()
              if not k.startswith('signal:') or k[7:] in prior}
    trial['attempts']=attempts
    trial['status']='READY'
    trial['priority_nets']=list(dict.fromkeys(
        ([priority] if priority else []) + state.get('priority_nets',[])))
    # Permanent snapshot outside the live checkpoint directory.
    rescue=work/'recovery_archives'/f'rewind_{len(state.get("recoveries",[]))+1:02d}'
    require(not rescue.exists(),'Recovery archive destination already exists: '+str(rescue))
    rescue.mkdir(parents=True)
    shutil.copy2(work/(TOP+'.mag'),rescue/(TOP+'.mag'))
    json_write(rescue/'routing_progress.json',state)
    (rescue/'removed_checkpoints').mkdir()
    for file in (work/'checkpoints').glob('internal_*.mag'):
        count=int(file.stem.split('_')[1])
        if count>to_count:
            shutil.move(str(file),str(rescue/'removed_checkpoints'/file.name))
    trial['recoveries']=state.get('recoveries',[])+[{
        'from_count':current,'to_count':to_count,
        'priority_net':priority,'archive':str(rescue)}]
    shutil.copy2(work/(CAND+'.mag'),work/(TOP+'.mag'))
    json_write(work/'routing_progress.json',trial)
    state.clear();state.update(trial)
    print(f'REWIND VERIFIED: {current} -> {to_count} routes; archive={rescue}',flush=True)

def try_io(work,state,rows,lower,nets,name,rc,timeout,max_attempts):
    points=nets[name];old=read_layout(work/(TOP+'.mag'))[1]
    attempted=0;last=[]
    for cand,pad_y in io_opts(name,points):
        if attempted>=max_attempts:break
        # Keep old port indices unique, with a gap left by removed Cout (index 13).
        index=100+list(EXT_IN+EXT_OUT).index(name)
        tcl,shapes=route_m2m3(name,points,cand.bx,cand.dy,port=name,port_index=index,pad_y=pad_y)
        if static_overlap(shapes,old):continue
        attempted+=1;tag=f'io_{name}_{attempted:03d}'
        (work/(CAND+'.mag')).unlink(missing_ok=True)
        rcm=magic(work,tcl,work/(tag+'.magic.log'),rc,timeout)
        if rcm or not (work/(CAND+'.mag')).is_file():
            last.append({'reason':'Magic generate','exit':rcm});continue
        ok,details=commit_candidate(work,state,rows,lower,rc,timeout,tag,port=name)
        if ok:return True,{'trials':attempted,'trunk_um':cand.bx/100,'shift_um':cand.dy/100}
        last.append(details)
    return False,{'attempted':attempted,'last':last[-3:]}

def try_link(work,state,rows,lower,rc,timeout):
    (work/(CAND+'.mag')).unlink(missing_ok=True)
    command=build_power_link();code=magic(work,command,work/'power_link_magic.log',rc,timeout)
    if code or not (work/(CAND+'.mag')).is_file():return False,{'reason':'Power-link Magic failure','exit':code}
    trial=dict(state);trial['power_linked']=True
    ok,details=audit_state(work,trial,rows,lower,rc,timeout,'power_link',candidate=True)
    if ok:
        shutil.copy2(work/(CAND+'.mag'),work/(TOP+'.mag'))
        shutil.copy2(work/(TOP+'.mag'),work/'checkpoints'/'power_link.mag')
    return ok,details

def power_route_plans(supply):
    """Interleave genuinely different power paths within a small try budget.

    The previous router exhausted all 21 attempts on one M5 track before
    trying any M4 escapes or alternate via heights. Checkpoint candidates
    still undergo complete Magic DRC and extracted-connectivity audits.
    """
    if supply == 'GND':
        return (
            ('m5', 0, 0), ('m5_late', 0, 1000), ('m5_late', 0, 800),
            ('m5_late', 0, 1200),
            ('m5', 500, 0), ('m5_late', 500, 1000),
            ('m5', -500, 0), ('m5_late', -500, 1000),
            ('m5_late', 0, 1600), ('m5', 1000, 0),
            ('m5_late', 1000, 1000), ('m5', -1000, 0),
            ('m5_late', -1000, 1000),
        )
    require(supply == 'VDD', 'Unsupported supply for power routing')
    return (
        ('m4', 0, 0), ('m5', 0, 0),
        ('m5_late', 0, 1000), ('m5_late', 0, 800),
        ('m5_late', 0, 1200), ('m5', 500, 0),
        ('m5_late', 500, 1000), ('m5', -500, 0),
        ('m5_late', -500, 1000),
    )


def _power_painted_high_layers(tcl):
    """Read our own generated Magic boxes; no assumptions about drawn vias.

    The output is used only to reject obviously colliding candidates. Magic
    DRC and extraction are always required to approve any candidate.
    """
    rectangles={'metal4': [], 'metal5': []}
    box=None
    for raw in tcl.splitlines():
        bits=raw.split()
        if len(bits)==6 and bits[:2]==['box','values']:
            box=tuple(round(float(x.removesuffix('um'))*100) for x in bits[2:])
        elif len(bits)==2 and bits[0]=='paint' and bits[1] in rectangles:
            require(box is not None, 'Paint without preceding box')
            rectangles[bits[1]].append(box)
    return rectangles


def _power_high_layer_clear(tcl, old, supply, margin=180):
    """Reject same-layer M4/M5 crossings in the currently accepted layout.

    An intentional connection to the existing supply bus is exempted. This
    check is deliberately conservative for every OTHER overlap; it cannot
    replace complete Magic DRC and extracted connectivity checks.
    """
    proposal=_power_painted_high_layers(tcl)
    for layer in ('metal4','metal5'):
        for a in proposal[layer]:
            for b in old.get(layer, ()):
                if supply=='GND' and layer=='metal5' and b[1]>=219500:
                    continue  # Existing continuous GND M5 bus near 935um
                if supply=='VDD' and layer=='metal4' and b[1]<=200000<=b[3]:
                    continue  # Existing VDD M4 bus near 910um
                if (a[0]<b[2]+margin and b[0]<a[2]+margin
                        and a[1]<b[3]+margin and b[1]<a[3]+margin):
                    return False
    return True


def power_route_candidates(work, placements, inst, supply):
    """Use actual *current* layout geometry to select unobstructed power paths.

    For a congested gate, M4 can first run SIDEWAYS (not toward the bus) to
    reach an M5 vertical corridor outside existing signal spans. A 5um grid
    is searched on both sides up to 250um. Screened routes are scored by
    jog length and preferred over routes already known to cross existing
    same-layer geometry. The latter remain last-resort alternatives, since
    same-net power overlap can be intentional and only extraction can tell.

    No geometry is modified while searching; every yielded route still goes
    through Magic, full DRC and the extracted connectivity/port audit.
    """
    _,old=read_layout(work/(TOP+'.mag'))
    anchors=[]
    for idx in range(21):
        pt=power_anchor(work,placements,inst,supply,idx)
        if pt is not None and pt not in anchors:
            anchors.append(pt)
    good=[];fallback=[];seen=set()
    for i,pt in enumerate(anchors):
        # First retain the existing near-pin strategies.
        plans=list(power_route_plans(supply))
        # Add lateral detours: a long M4 jog before a vertical M5 rise.
        # This can bypass overlapping horizontal M4 and M5 signal spans.
        for distance_um in range(5,251,5):
            for side in (-1,1):
                plans.append(('m5',side*distance_um*100,0))
        for mode,offset,escape in plans:
            key=(pt,mode,offset,escape)
            if key in seen:continue
            seen.add(key)
            candidate=(pt,mode,offset,escape)
            tcl=build_power_tap(inst,supply,pt,mode,offset,escape)
            # Penalize changes of anchor more than nearby via height shifts,
            # but favor shortest lateral detours over longer ones.
            cost=abs(offset)+abs(escape)//2+i*250
            if _power_high_layer_clear(tcl,old,supply):
                good.append((cost,candidate))
            else:
                fallback.append(candidate)
    return [candidate for _,candidate in sorted(good,key=lambda p:p[0])],fallback


def power_maze_candidates(work, placements, inst, supply, max_paths=6):
    """Plan bounded A* metal3/4/5 paths against the current accepted layout.

    The planner never edits the checkpoint. Its conservative geometry test is
    only a first pass: Magic full DRC plus extraction still decides acceptance.
    """
    _, old = read_layout(work/(TOP+'.mag'))
    anchors = []
    for idx in range(21):
        point = power_anchor(work, placements, inst, supply, idx)
        if point is not None and point not in anchors:
            anchors.append(point)
    produced = 0
    # Diversify pin anchors *before* offering alternate shapes at a single
    # pin. Repeated paths from a bad anchor should not consume every Magic
    # attempt. The router can escape sideways on Metal3 before its Via3.
    later = []
    for point in anchors:
        variants = iter(maze_variants(old, supply, point, limit=2))
        first = next(variants, None)
        if first is None:
            continue
        yield point,first
        produced += 1
        if produced >= max_paths:
            return
        later.append((point,variants))
    for point,variants in later:
        second = next(variants, None)
        if second is not None:
            yield point,second
            produced += 1
            if produced >= max_paths:
                return


def try_power(work,state,rows,lower,placements,inst,supply,rc,timeout,
              max_attempts,power_maze=False,verified_ext=None):
    """Mixed legacy and bounded A* power routing, all Magic audited.

    Try a few known working shapes first. If those fail, test novel maze
    routes, then retain the older geometric proposals as a fallback.
    The state is unchanged until commit_candidate validates the route.
    """
    name=f'{inst}/{supply}'
    if verified_ext is not None:
        if name in metal_supply_connections(verified_ext,rows):
            tag=f'pwr_{inst}_{supply}_existing'
            trial={**state,'power_taps':state['power_taps']+[name]}
            ok,details=audit_state(work,trial,rows,lower,rc,timeout,tag)
            if not ok:
                return False,details
            checkpoint=work/'checkpoints'/f'{len(state["routed_internal"]):02d}_{len(state["routed_io"]):02d}_{len(trial["power_taps"]):02d}_{tag}.mag'
            checkpoint.parent.mkdir(exist_ok=True)
            shutil.copy2(work/(TOP+'.mag'),checkpoint)
            return True,{'trials':0,'mode':'existing',**details}

    tried=0; last=[]
    screened,fallback=power_route_candidates(work,placements,inst,supply)
    failed=state.get('failed') or {}
    fixed_first=0 if failed.get('name')==name and power_maze else 4
    def plans():
        for pt,mode,offset,escape in screened[:fixed_first]:
            yield pt,mode,offset,escape,None
        if power_maze:
            for pt,route in power_maze_candidates(work,placements,inst,supply):
                yield pt,'maze',0,0,route
        # Keep fixed paths with possible same-net overlap as a fallback.
        for pt,mode,offset,escape in itertools.chain(screened[fixed_first:],fallback):
            yield pt,mode,offset,escape,None

    for point,mode,offset,escape_dy,maze_route in plans():
        if tried>=max_attempts: break
        tried+=1
        suffix=f'maze_{tried:02d}' if maze_route is not None else f'{tried:02d}'
        tag=f'pwr_{inst}_{supply}_{suffix}'
        (work/(CAND+'.mag')).unlink(missing_ok=True)
        if maze_route is None:
            tcl=build_power_tap(inst,supply,point,mode,offset,escape_dy)
        else:
            tcl=build_maze_power_tcl(inst,supply,point,maze_route)
        code=magic(work,tcl,work/(tag+'.magic.log'),rc,timeout)
        info={'mode':mode,'anchor_um':[v/100 for v in point]}
        if maze_route is None:
            info.update(track_offset_um=offset/100,transition_offset_um=escape_dy/100)
        else:
            info.update(maze_cost=maze_route.cost,maze_expanded=maze_route.expanded,
                        maze_nodes=len(maze_route.points))
        if code or not (work/(CAND+'.mag')).is_file():
            last.append({**info,'reason':'Magic generation failure','exit':code})
            continue
        ok,details=commit_candidate(work,state,rows,lower,rc,timeout,tag,
                                    power=name)
        if ok:return True,{'trials':tried,**info,**details}
        last.append({**info,'detail':details})
    return False,{'attempted':tried,'last':last[-3:]}

def main(argv=None):
    p=argparse.ArgumentParser(description='Route all remaining 16-bit nets, ports and power (Magic + extraction checks)')
    p.add_argument('--run',type=Path,required=True,help='Placement run containing verified 8-bit seed + 75 additional gates')
    p.add_argument('--max-signal-attempts',type=int,default=70)
    p.add_argument('--max-io-attempts',type=int,default=90)
    p.add_argument('--max-power-attempts',type=int,default=21)
    p.add_argument('--power-maze',action='store_true',
                   help='Enable bounded Metal3/4/5 A* fallback for power taps')
    p.add_argument('--timeout',type=int,default=150)
    p.add_argument('--rewind-to',type=int,help='Audit and restore an earlier internal-net checkpoint before routing')
    p.add_argument('--auto-recover',action='store_true',help='Allow bounded rewind and blocked-net priority replay')
    p.add_argument('--conflict-recover',action='store_true',help='Choose rewind from actual checkpoint geometry, instead of fixed depth')
    p.add_argument('--max-recoveries',type=int,default=2,help='Maximum automatic rewinds (default 2)')
    p.add_argument('--rewind-depth',type=int,default=8,help='Maximum prior signal nets to rewind on failure')
    p.add_argument('--magicrc',type=Path,default=RC)
    args=p.parse_args(argv)
    try:
        work=args.run.resolve()
        require((work/'placement_manifest.json').is_file(),'Run placer first')
        require(json.loads((work/'placement_manifest.json').read_text())['status']=='PLACED_129_DRC_0','Placement was not DRC verified')
        require(shutil.which('magic') and args.magicrc.is_file(),'Magic + sky130A rcfile required')
        rows,placements,cells,nets,lower,remaining=cells_and_nets(work)
        state_path=work/'routing_progress.json'
        if state_path.is_file():
            state=json.loads(state_path.read_text())
            for name,digest in state['source_sha256'].items():require(sha(work/name)==digest,'Source changed: '+name)
        else:
            state=new_progress(work,rows,lower,remaining)
            json_write(state_path,state)
        print(f'16-bit seed: 129 gates, {len(lower)} lower nets already routed, {len(remaining)} new internal nets',flush=True)
        def check_state():
            ok,details=audit_state(work,state,rows,lower,args.magicrc,args.timeout,'baseline')
            require(ok,'Checkpoint fails independent Magic audit: '+repr(details))
        check_state()
        require(args.max_recoveries>=0 and args.rewind_depth>=1, 'Invalid recovery limits')
        require(not args.conflict_recover or args.auto_recover,
                '--conflict-recover requires --auto-recover')
        if args.rewind_to is not None:
            rewind_internal(work,state,rows,lower,args.magicrc,args.timeout,args.rewind_to)
            check_state()
        def remember(stage,name,ok,details):
            state['failed']=None if ok else {'stage':stage,'name':name,'details':details}
            state['last_modified']=datetime.datetime.now().isoformat()
            state['status']='RUNNING' if ok else 'STOPPED_NO_VERIFIED_ROUTE'
            state['attempts'][f'{stage}:{name}']=details
            json_write(state_path,state)
        while len(state['routed_internal'])<len(remaining):
            pending=route_order(nets,remaining,state)
            require(bool(pending),'No remaining signal net found despite incomplete routing')
            net=pending[0]
            print(f'ROUTE SIGNAL {net} ({len(state["routed_internal"])+1}/{len(remaining)})',flush=True)
            ok,detail=try_internal(work,state,rows,lower,nets,net,args.magicrc,
                                   args.timeout,args.max_signal_attempts,remaining)
            if not ok:
                remember('signal',net,False,detail)
                can_recover=(args.auto_recover and
                             len(state.get('recoveries',[]))<args.max_recoveries and
                             len(state['routed_internal'])>1)
                if can_recover:
                    if args.conflict_recover:
                        to_count, diagnosis = choose_conflict_rewind(
                            work, state, nets, remaining, net, args.rewind_depth)
                        state['last_conflict_diagnosis'] = {'blocked':net, **diagnosis}
                        json_write(state_path,state)
                        if to_count is None:
                            print('CONFLICT-RECOVER: no usable saved checkpoint in '
                                  f'last {args.rewind_depth} routes; leaving current '
                                  'state unchanged', flush=True)
                            return 5
                        print(f'CONFLICT-RECOVER: blocked {net}; rewind '
                              f'{len(state["routed_internal"])} -> {to_count}; '
                              f'candidate {diagnosis["mode"]}; '
                              f'first geometry {diagnosis["candidate"]}',flush=True)
                    else:
                        to_count=max(1,len(state['routed_internal'])-args.rewind_depth)
                        print(f'AUTO-RECOVER: blocked {net}; attempt verified rewind to {to_count}',flush=True)
                    rewind_internal(work,state,rows,lower,args.magicrc,args.timeout,
                                    to_count,priority=net)
                    check_state()
                    continue
                print('STOPPED: no fully validated signal route; see routing_progress.json',flush=True)
                return 5
            state['routed_internal'].append(net);remember('signal',net,True,detail)
            print(' PASS DRC 0 + extraction',flush=True)
        for port in EXT_IN+EXT_OUT:
            if port in state['routed_io']:continue
            print(f'ROUTE I/O {port} ({len(state["routed_io"])+1}/{len(EXT_IN+EXT_OUT)})',flush=True)
            ok,detail=try_io(work,state,rows,lower,nets,port,args.magicrc,args.timeout,args.max_io_attempts)
            if not ok:
                remember('io',port,False,detail)
                print('STOPPED: no fully validated I/O route; see routing_progress.json',flush=True)
                return 6
            state['routed_io'].append(port);remember('io',port,True,detail)
            print(' PASS DRC 0 + extraction + physical port',flush=True)
        if not state['power_linked']:
            print('CONNECT EXISTING 4-BIT VDD/GND TO EXTENSION POWER BUSES',flush=True)
            ok,detail=try_link(work,state,rows,lower,args.magicrc,args.timeout)
            if not ok:
                remember('power_link','VDD_GND',False,detail);return 7
            state['power_linked']=True;remember('power_link','VDD_GND',True,detail)
            print(' PASS DRC 0 + extraction',flush=True)
        # The layout can change during signal, I/O or bus routing. Use an
        # extraction of the accepted power-routing seed before examining pins.
        ok,detail=audit_state(work,state,rows,lower,args.magicrc,args.timeout,'power_seed')
        require(ok,'Power-routing seed failed its audit: '+repr(detail))
        verified_ext=Path(detail['ext_file'])
        upper=[r['magic_instance'] for r in rows if r['origin']=='upper8']
        for inst in upper:
            for supply in POWER:
                name=f'{inst}/{supply}'
                if name in state['power_taps']:continue
                print(f'ROUTE SUPPLY {name} ({len(state["power_taps"])+1}/{2*len(upper)})',flush=True)
                ok,detail=try_power(work,state,rows,lower,placements,inst,supply,
                                    args.magicrc,args.timeout,args.max_power_attempts,args.power_maze,
                                    verified_ext=verified_ext)
                if not ok:
                    remember('power',name,False,detail);return 8
                verified_ext=Path(detail['ext_file'])
                state['power_taps'].append(name);remember('power',name,True,detail)
                print(' PASS DRC 0 + full supply connectivity',flush=True)
        require(len(state['routed_internal'])==len(remaining) and len(state['routed_io'])==len(EXT_IN+EXT_OUT) and len(state['power_taps'])==2*len(upper),
                'Router finished before expected all routes')
        ok,detail=audit_state(work,state,rows,lower,args.magicrc,args.timeout,'final_route_audit')
        require(ok,'Final router audit failed: '+repr(detail))
        state['status']='FULL_16BIT_DRC_0_EXTRACTED_NOT_LVS'
        json_write(state_path,state)
        print(f'PASS: {len(remaining)} internal nets + {len(EXT_IN+EXT_OUT)} upper I/O + {2*len(upper)} extension power pins',flush=True)
        print(f'PASS: 129 gate layout, 0 DRC; route layout: {work/(TOP+".mag")}',flush=True)
        print('NOT LVS: verification must still compare to original full 16-bit Xschem',flush=True)
        return 0
    except (OSError,ValueError,KeyError,json.JSONDecodeError) as ex:
        print('ERROR (routing):',ex,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
