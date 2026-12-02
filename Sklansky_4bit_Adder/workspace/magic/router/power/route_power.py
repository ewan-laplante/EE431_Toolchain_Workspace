#!/usr/bin/env python3
"""Experimental, rollback-safe power router for repaired SKY130 Sklansky4.

Use ONLY the accepted output from Sklansky4XORRepairV2.
Every accepted power tap passes new Magic DRC, port declaration, extraction,
all 17 internal net checks, all 13 signal I/O checks, and supply-node checks.
Original user layouts and corrected XOR source are never modified.
This DOES NOT constitute full-adder LVS, PEX, timing or tapeout signoff.
"""
from __future__ import annotations
import argparse
from collections import Counter
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from layout_data import read_layout, read_placement, SCALE, boxpaint
from spice_check import check, parse_spice

HERE = Path(__file__).resolve().parent
RC = Path('/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc')
CELLS = ('AND','OR','XOR','NAND','NOR','inverter')
OTHER = ('placement_map.csv','Sklansky_4bit_Placed.mag','Sklansky_4bit_Signal_Routes.net')
TOP_SOURCE='Sklansky_4bit_IO_Routed_XOR_Repaired'
TOP='Sklansky_4bit_Power_Routed'
CAND='Sklansky_4bit_Power_Candidate'
IO_INPUTS=('A0','B0','A1','B1','A2','B2','A3','B3')
IO_OUTPUTS=('S0','S1','S2','S3','Cout')
ALL_IO=IO_INPUTS+IO_OUTPUTS
OUT_GATE={'S0':'S0','S1':'S1','S2':'S2','S3':'S3','Cout':'G3_0'}
INTERNAL={'G0','G2_0','P1_0','S0','P2_and_G1_0','P3_2_and_G1_0','P1',
          'G1_0','P1_and_G0','P3_and_G2','G3_2','P3_2','G1','G3','P2','G2','P3'}
RAILS={'VDD': {'bus_x': 98000, 'port_y': 91000, 'port_index':14, 'direction':'e'},
       'GND': {'bus_x':-25000, 'port_y': 93500, 'port_index':15, 'direction':'w'}}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def ensure(ok,message):
    if not ok:raise ValueError(message)
def save_json(path,thing):
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(thing,sort_keys=True,indent=2)+'\n')
    temp.replace(path)
def rect(x1,y1,x2,y2):
    ensure(x1<x2 and y1<y2,f'Bad rectangle {x1,y1,x2,y2}')
    return (int(x1),int(y1),int(x2),int(y2))
def square(x,y,h):return rect(x-h,y-h,x+h,y+h)
def segment(x,y,u,v,h):
    ensure(x==u or y==v,'Segment not Manhattan')
    return rect(min(x,u)-h,min(y,v)-h,max(x,u)+h,max(y,v)+h)


def get_accepted(seed):
    ensure(seed.is_dir(),f'Missing repair run: {seed}')
    report=json.loads((seed/'repair_report.json').read_text())
    ensure(report.get('status')=='XOR_MASTER_REPAIRED_DRC_AND_EXTRACTION_VERIFIED',
           'The XOR repair run is not verified and accepted')
    ensure(report.get('selected_candidate') is not None,'No accepted repair candidate')
    accepted=seed/'accepted'
    ensure(Path(report.get('accepted_layout','')).resolve()==(accepted/(TOP_SOURCE+'.mag')).resolve(),
           'Accepted repaired top does not match repair report')
    for name in [f'{n}.mag' for n in CELLS]+list(OTHER)+[TOP_SOURCE+'.mag']:
        ensure((accepted/name).is_file(),f'Missing accepted source file {name}')
    source=HERE/'input'
    for name in [f'{n}.mag' for n in CELLS if n!='XOR']+list(OTHER):
        ensure(sha(accepted/name)==sha(source/name),f'Source unexpectedly changed: {name}')
    xor_text=(accepted/'XOR.mag').read_text()
    ensure('rlabel space ' not in xor_text,'Accepted XOR still has empty-space labels')
    ensure('rlabel metal1 1250 2750 1250 2750 7 VDD' in xor_text,'XOR VDD power repair missing')
    ensure('rlabel metal1 1300 -1000 1300 -1000 7 GND' in xor_text,'XOR GND power repair missing')
    ensure('rect 110 490 140 510' in xor_text and 'rect 100 475 210 525' in xor_text,
           'Expected verified XOR logic contact repair missing; stop before routing')
    return accepted


def placements_and_order(seed):
    placements=read_placement(seed/'Sklansky_4bit_Placed.mag')
    ensure(read_placement(seed/(TOP_SOURCE+'.mag'))==placements,'Gate placement changed in repair')
    with (seed/'placement_map.csv').open(newline='') as f:rows=list(csv.DictReader(f))
    ensure(len(rows)==22 and len(placements)==22,'Must have exactly 22 gates')
    for row in rows:
        name=row['magic_instance']
        ensure(name in placements and placements[name].cell==row['cell'],f'Gate mismatch {name}')
    # Route one VDD and one GND per placed gate.  First test G0 both ways.
    order=[(r['magic_instance'],pin) for r in rows for pin in ('VDD','GND')]
    return rows,placements,order


def metal1_anchor(work,placed,inst,supply,step=0):
    """Find a candidate point inside physically drawn metal1 of selected gate."""
    gate=placed[inst]
    labels,shapes=read_layout(work/(gate.cell+'.mag'))
    labs=labels.get(supply,[])
    ensure(len(labs)==1 and labs[0].layer=='metal1',
           f'{gate.cell}/{supply}: missing unique Metal1 supply label')
    lab=labs[0]
    cx=(lab.x1+lab.x2)//2;cy=(lab.y1+lab.y2)//2
    # Candidate sequence favors labels and small shifts on existing metal1;
    # Magic DRC/extraction is the final authority for via-stack legality.
    variants=((0,0),(0,45),(0,-45),(45,0),(-45,0),
              (85,0),(-85,0),(0,85),(0,-85),
              (130,0),(-130,0),(130,45),(-130,-45),
              (250,0),(-250,0),(400,0),(-400,0),
              (0,130),(0,-130),(650,0),(-650,0))
    dx,dy=variants[step%len(variants)]
    # Every candidate must have 0.26um of drawn Metal1 enclosure.
    for x1,y1,x2,y2 in shapes.get('metal1',[]):
        x=cx+dx;y=cy+dy
        if x1+26<=x<=x2-26 and y1+26<=y<=y2-26:
            return (*gate.world(x,y),[x,y],(dx,dy))
    return None


def power_plan(accepted):
    rows,placements,order=placements_and_order(accepted)
    result={}
    for inst,supply in order:
        points=[]
        for k in range(21):
            p=metal1_anchor(accepted,placements,inst,supply,k)
            if p and (p[0],p[1]) not in points:points.append((p[0],p[1]))
        result[f'{inst}/{supply}']=points
    return rows,placements,order,result


def route_script(inst,supply,point,create_port):
    """Candidate Magic Tcl: metal1->via1->metal2->via2->metal3->via3->metal4.

    Metal4 VDD runs rightwards, Metal4 GND leftwards.  A wide separation
    prevents the two long power spines from crossing each other.  Candidate
    is ALWAYS subject to DRC and extraction checks before acceptance.
    """
    x,y=point
    bus=RAILS[supply]['bus_x'];py=RAILS[supply]['port_y']
    out=[f'# Experimental power tap: {inst}/{supply}',f'load {TOP}',
         'select top cell',f'puts "PWR_BEGIN {inst}/{supply}"']
    def put(layer,b):out.extend(boxpaint(b,layer))
    put('metal1',square(x,y,28))
    put('via1',square(x,y,18))
    put('metal2',square(x,y,30))
    put('via2',square(x,y,20))
    put('metal3',square(x,y,34))
    put('via3',square(x,y,24))
    put('metal4',square(x,y,44))
    put('metal4',segment(x,y,bus,y,38))
    put('metal4',segment(bus,y,bus,py,40))
    put('metal4',square(bus,py,85))
    if create_port:
        # Mark a conductive metal4 landing pad with a genuine Magic port.
        out.extend(boxpaint(square(bus,py,10),'metal4')[:-1])
        out.append(f'label {supply} center metal4')
        r=RAILS[supply]
        out.append(f'port {supply} make {r["port_index"]} {r["direction"]}')
        out.append(f'port {supply} class {"power" if supply=="VDD" else "ground"}')
        out.append(f'port {supply} use power')
    out += [f'save {CAND}',f'puts "PWR_SAVED {inst}/{supply}"','quit -noprompt']
    return '\n'.join(out)+'\n'


def run_magic(work,script,log,exe,rc,timeout):
    try:
        p=subprocess.run([exe,'-dnull','-noconsole','-rcfile',str(rc)],
                         input=script,cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                         text=True,timeout=timeout,check=False)
        log.write_text(p.stdout)
        return p.returncode
    except subprocess.TimeoutExpired as exc:
        log.write_text(f'Magic timed out after {timeout}s: {exc}\n')
        return 124


def audit(work,top,prefix,exe,rc,timeout):
    tcl='\n'.join((
        f'load {top}', 'select top cell','expand','drc style drc(full)',
        'box values -500um -200um 1400um 1100um','drc check','drc catchup',
        'set count [drc list count total]', 'puts "PWR_DRC_COUNT: $count"',
        'if {$count > 0} { puts "PWR_DRC_FIRST: [drc list find 1]" }',
        'set pc_status [catch {port check} pc_value]',
        'if {$pc_status} { puts "PWR_PORT_ERRORS: -1" } elseif {$pc_value eq ""} { puts "PWR_PORT_ERRORS: 0" } elseif {[string is integer -strict $pc_value]} { puts "PWR_PORT_ERRORS: $pc_value" } else { puts "PWR_PORT_ERRORS: -1" }',
        'if {$count == 0} { extract all; ext2spice lvs;',
        f'ext2spice -o {prefix}.spice;',
        'puts "PWR_EXTRACTED" }',
        'quit -noprompt',''))
    log=work/(prefix+'.log');code=run_magic(work,tcl,log,exe,rc,timeout)
    contents=log.read_text(errors='replace')
    nums=re.findall(r'PWR_DRC_COUNT:\s*(\d+)',contents)
    portnums=re.findall(r'PWR_PORT_ERRORS:\s*(-?\d+)',contents)
    sp=work/(prefix+'.spice')
    return {'exit':code,'drc':int(nums[-1]) if nums else None,
            'port_errors':int(portnums[-1]) if portnums else None,
            'extracted': 'PWR_EXTRACTED' in contents and sp.is_file(),
            'spice':sp if sp.is_file() else None,'log':log,
            'first_drc':(re.findall(r'PWR_DRC_FIRST:\s*(.*)',contents) or [None])[-1]}


def logical_top_signature(spice,top):
    lines=[]
    for raw in spice.read_text().splitlines():
        s=raw.strip()
        if not s or s.startswith(('*',';')):continue
        if s.startswith('+') and lines:lines[-1]+=' '+s[1:].strip()
        else:lines.append(s)
    for line in lines:
        bits=line.split()
        if len(bits)>=3 and bits[0].lower()=='.subckt' and bits[1].lower()==top.lower():
            return [p.lower() for p in bits[2:] if p.lower()!='params:' and '=' not in p]
    return None


def top_port_defs(mag):
    ports={};prev=None
    for line in mag.read_text().splitlines():
        bits=line.split()
        if bits and bits[0]=='rlabel':
            prev=(bits[-1],bits[1])
        elif bits and bits[0]=='port' and prev:
            ports[prev[0]]=(prev[1],bits[1:])
            prev=None
        elif bits and bits[0]!='port':prev=None
    return ports


def audit_connectivity(spice,mag,rows,committed):
    issues=[]
    pinmap,missing=parse_spice(spice,{r['magic_instance'].lower() for r in rows})
    if missing:issues.append({'missing':missing[:4]})
    # All signal terminals, including the eight common input nets, must still
    # have the original correct connectivity and no shorts to any power pin.
    signals=check(spice,rows,sorted(INTERNAL|set(IO_INPUTS)))
    if not signals['passed']:
        issues.append({'signal_net_issue':{k:signals[k][:3] for k in
                       ('missing','shorts','opens','power_shorts')}})
    sig=logical_top_signature(spice,CAND if mag.stem==CAND else TOP)
    required={p.lower() for p in ALL_IO}
    power_ports={s.lower() for _,s in committed}
    if sig is None or set(sig)!=required|power_ports or len(sig)!=len(required|power_ports):
        issues.append({'top_level_ports':sig,'expected':sorted(required|power_ports)})
    actual_ports=top_port_defs(mag)
    for p in ALL_IO:
        if p not in actual_ports:issues.append({'missing_original_Magic_signal_port':p})
    for supply in power_ports:
        name=supply.upper()
        if name not in actual_ports or actual_ports[name][0]!='metal4':
            issues.append({'missing_physical_power_port':name})
    for port,gate in OUT_GATE.items():
        observed=pinmap.get((gate.lower(),'y'))
        if observed!=port.lower():issues.append({'output_changed':port,'node':observed})
    for port in IO_INPUTS:
        for r in rows:
            for pin,col in (('a','input_a'),('b','input_b')):
                if r[col].lower()==port.lower():
                    observed=pinmap.get((r['magic_instance'].lower(),pin))
                    if observed!=port.lower():issues.append({'input_changed':port,'pin':(r['magic_instance'],pin),'node':observed})
    for inst,supply in committed:
        key=(inst.lower(),supply.lower())
        n=pinmap.get(key)
        if n!=supply.lower():issues.append({'power_pin_not_connected':f'{inst}/{supply}','node':n})
    # Reject physical shorts between VDD and GND and between supply and signals.
    vdd_nodes={n for k,n in pinmap.items() if k[1]=='vdd'}
    gnd_nodes={n for k,n in pinmap.items() if k[1]=='gnd'}
    merged=vdd_nodes & gnd_nodes
    if merged:
        issues.append({'power_short':'VDD and GND merged in extracted gate terminals',
                       'nodes':sorted(merged)})
    for k,n in pinmap.items():
        if k[1] in ('a','b','y') and n in {'vdd','gnd'}:
            issues.append({'power_signal_short':k,'node':n})
    return {'passed':not issues,'issues':issues,'signal_check_passed':signals['passed'],
            'power_contacts_verified':len(committed),'physical_ports':sorted(actual_ports)}


def new_run(base):
    base.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
    for i in range(100):
        folder=base/('power_'+stamp+(f'_{i}' if i else ''))
        if not folder.exists():folder.mkdir();return folder
    raise ValueError('Failed to allocate a new run directory')


def prepare(seed,args):
    accepted=get_accepted(seed)
    rows,placements,order,points=power_plan(accepted)
    if args.resume:
        work=args.resume.resolve()
        s=work/'power_progress.json'
        ensure(s.is_file(),f'No power_progress.json in {work}')
        progress=json.loads(s.read_text())
        ensure(progress.get('repair_run')==str(seed), 'Resumed with different source repair run')
        ensure(progress.get('xor_master_sha256')==sha(accepted/'XOR.mag'),'XOR changed since run began')
        ensure(progress.get('repaired_layout_sha256')==sha(accepted/(TOP_SOURCE+'.mag')),
               'Original repaired signal-routed layout changed')
        ensure((work/(TOP+'.mag')).is_file(), 'Missing routed power checkpoint')
        for name,digest in progress.get('master_sha256',{}).items():
            ensure((work/name).is_file() and sha(work/name)==digest,
                   f'Gate master changed after routing began: {name}')
    else:
        work=new_run(args.output.resolve())
        for name in [f'{n}.mag' for n in CELLS]+list(OTHER):
            shutil.copy2(accepted/name,work/name)
        shutil.copy2(accepted/(TOP_SOURCE+'.mag'),work/(TOP+'.mag'))
        (work/'trials').mkdir();(work/'checkpoints').mkdir()
        progress={'created':datetime.now().isoformat(timespec='seconds'),
                  'repair_run':str(seed),'repaired_layout_sha256':sha(accepted/(TOP_SOURCE+'.mag')),
                  'xor_master_sha256':sha(accepted/'XOR.mag'),
                  'master_sha256':{f'{n}.mag':sha(accepted/(n+'.mag')) for n in CELLS},
                  'accepted_connections':[], 'failures':{}, 'cursors':{},
                  'status':'PREPARED_NO_POWER','power_routed':False,'full_lvs_passed':False,
                  'gate_count':22,'total_power_connections':44,'signal_ports_preserved':13,
                  'signal_nets_preserved':17,
                  'note':'Experimental incremental supply route, NOT LVS / tapeout signoff.'}
        save_json(work/'power_progress.json',progress)
    ensure(read_placement(work/(TOP+'.mag'))==placements,
           'Power route checkpoint altered the original 22-gate placement')
    return work,progress,rows,placements,order,points


def attempt(work,progress,rows,placements,inst,supply,points,exe,rc,max_candidates,timeout):
    key=f'{inst}/{supply}';cur=progress['cursors'].get(key,0)
    count=0;failure=Counter();last=[]
    approved=[tuple(p.split('/')) for p in progress['accepted_connections']]
    first_of_supply=not any(p[1]==supply for p in approved)
    for i in range(cur,min(len(points),cur+max_candidates)):
        progress['cursors'][key]=i+1;count+=1
        p=points[i]
        tcl=route_script(inst,supply,p,first_of_supply)
        ident=f'{inst}_{supply}_{i:03d}'
        (work/'trials'/(ident+'.tcl')).write_text(tcl)
        (work/(CAND+'.mag')).unlink(missing_ok=True)
        code=run_magic(work,tcl,work/'trials'/(ident+'.create.log'),exe,rc,timeout)
        if code or not (work/(CAND+'.mag')).is_file():
            failure['candidate_not_generated']+=1;last.append({'candidate':i,'error':'Magic generation failed','exit':code});continue
        if read_placement(work/(CAND+'.mag'))!=placements:
            failure['instance_placement_changed']+=1;last.append({'candidate':i,'error':'Gate placement changed'});continue
        aud=audit(work,CAND,'trials/'+ident+'.audit',exe,rc,timeout)
        if aud['exit'] or aud['drc']!=0 or aud['port_errors']!=0 or not aud['extracted']:
            failure['drc_or_extract_failed']+=1
            last.append({'candidate':i,'drc':aud['drc'],'port_errors':aud['port_errors'],
                         'first_drc':aud['first_drc'],'log':str(aud['log'])});continue
        checked=audit_connectivity(aud['spice'],work/(CAND+'.mag'),rows,approved+[(inst,supply)])
        if not checked['passed']:
            failure['extracted_connectivity_failed']+=1
            last.append({'candidate':i,'issues':checked['issues'][:3]});continue
        shutil.copy2(work/(CAND+'.mag'),work/(TOP+'.mag'))
        ck=work/'checkpoints'/f'after_{len(approved)+1:02d}_{inst}_{supply}.mag'
        shutil.copy2(work/(TOP+'.mag'),ck)
        (work/(CAND+'.mag')).unlink(missing_ok=True)
        return {'success':True,'candidate':i,'metal4_bus_x_um':RAILS[supply]['bus_x']/SCALE,
                'top_pin_x_um':p[0]/SCALE,'top_pin_y_um':p[1]/SCALE,
                'checkpoint':str(ck.relative_to(work)),'attempts':count,'failures':dict(failure)}
    (work/(CAND+'.mag')).unlink(missing_ok=True)
    return {'success':False,'attempts':count,'failures':dict(failure),'recent':last[-5:]}


def main(argv=None):
    ap=argparse.ArgumentParser(description='Non-destructive Magic VDD/GND routing with per-tap DRC and extraction')
    ap.add_argument('--repair-run',type=Path,required=True,
                    help='Sklansky4XORRepairV2/runs/repair_* (must have accepted folder)')
    ap.add_argument('--resume',type=Path,help='Previous Sklansky4PowerRouter/runs/power_*')
    ap.add_argument('--output',type=Path,default=HERE/'runs')
    op=ap.add_mutually_exclusive_group(required=True)
    op.add_argument('--prepare',action='store_true')
    op.add_argument('--execute',action='store_true')
    ap.add_argument('--max-connections',type=int,default=2)
    ap.add_argument('--max-candidates',type=int,default=12)
    ap.add_argument('--timeout',type=int,default=180)
    ap.add_argument('--magicrc',type=Path,default=RC)
    args=ap.parse_args(argv)
    if args.max_candidates<1 or args.max_connections<0 or args.timeout<1:
        ap.error('Invalid argument range')
    try:
        seed=args.repair_run.resolve()
        work,progress,rows,placements,order,points=prepare(seed,args)
        print(f'RUN: {work}',flush=True)
        print('SOURCE: accepted XOR master repair; 22 unchanged gates, 17 internal nets, 13 I/O ports.',flush=True)
        print('SCOPE: 44 supply taps + 2 top-level power ports; NO full LVS.',flush=True)
        if args.prepare:
            plan={'order':[f'{inst}/{supply}' for inst,supply in order],
                  'first_anchors':{k:[[x,y] for x,y in v[:2]] for k,v in points.items()}}
            save_json(work/'power_plan.json',plan)
            print('PREPARED: power_plan.json. Run --execute --resume to begin.');return 0
        exe=shutil.which('magic');rc=args.magicrc.resolve()
        ensure(exe and rc.is_file(),'Magic binary or sky130A.magicrc unavailable')
        aud=audit(work,TOP,'baseline',exe,rc,args.timeout)
        ensure(aud['exit']==0 and aud['drc']==0 and aud['port_errors']==0 and aud['extracted'],
               f'Baseline DRC/extraction failed: {aud}')
        accepted=[tuple(p.split('/')) for p in progress['accepted_connections']]
        good=audit_connectivity(aud['spice'],work/(TOP+'.mag'),rows,accepted)
        ensure(good['passed'],f'Baseline connectivity failed: {good["issues"][:4]}')
        print(f'BASELINE PASS: DRC=0, signal nets and ports preserved; {len(accepted)}/44 power taps.',flush=True)
        pending=[(inst,supply) for inst,supply in order if f'{inst}/{supply}' not in progress['accepted_connections']]
        for inst,supply in pending[:args.max_connections]:
            key=f'{inst}/{supply}'
            print(f'ROUTING {key}',flush=True)
            candidates=points[key]
            if not candidates:
                result={'success':False,'error':'No conductive metal1 anchors found'}
            else:
                result=attempt(work,progress,rows,placements,inst,supply,candidates,exe,rc,
                               args.max_candidates,args.timeout)
            if result['success']:
                progress['accepted_connections'].append(key)
                progress['failures'].pop(key,None)
                progress.setdefault('success',{})[key]=result
                print(f'  PASS: DRC=0, extracted power connectivity, no signal shorts ({len(progress["accepted_connections"])}/44)',flush=True)
            else:
                progress['failures'][key]=result
                print(f'  NOT ROUTED: {result.get("attempts",0)} candidate(s); see report/trials',flush=True)
            progress['remaining_connections']=[f'{i}/{s}' for i,s in order
                                              if f'{i}/{s}' not in progress['accepted_connections']]
            progress['status']='PARTIAL_POWER_ROUTING_NOT_LVS'
            progress['last_modified']=datetime.now().isoformat(timespec='seconds')
            save_json(work/'power_progress.json',progress)
        remaining=[f'{i}/{s}' for i,s in order if f'{i}/{s}' not in progress['accepted_connections']]
        progress['remaining_connections']=remaining
        progress['power_routed']=len(remaining)==0
        progress['status']='ALL_44_POWER_TAPS_EXTRACTED_PENDING_LVS' if not remaining else 'PARTIAL_POWER_ROUTING_NOT_LVS'
        save_json(work/'power_progress.json',progress)
        print(f'RESULT: {len(progress["accepted_connections"])}/44 supply taps verified; {len(remaining)} remain.',flush=True)
        print('LAYOUT:',work/(TOP+'.mag'),flush=True)
        print('REPORT:',work/'power_progress.json',flush=True)
        print('FULL NETGEN LVS NOT YET RUN.',flush=True)
        return 0 if not progress['failures'] else 6
    except (OSError,ValueError,KeyError,TypeError,json.JSONDecodeError,csv.Error) as exc:
        print(f'ERROR: {exc}',file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
