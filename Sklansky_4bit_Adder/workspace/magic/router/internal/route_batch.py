#!/usr/bin/env python3
"""Incremental, rollback-safe SKY130 routing experiment for the 4-bit Sklansky.

The pre-existing 22-cell placement and six master cells are immutable inputs.
Each proposed internal-signal route is tested in a temporary top-level cell;
only candidates that pass fresh Magic DRC and extracted pin connectivity/short
checks are committed. This is not a guaranteed detailed router or a full LVS.
"""
from __future__ import annotations
import argparse
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass

from layout_data import (CELL_NAMES, TOP, SCALE, Terminal, read_layout,
                         read_placement, signal_nets, fmtum, boxpaint)
# Direct script execution also needs the shared module in magic/router/.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from contact_recipe import terminal_escape_layers
from spice_check import check

HERE = Path(__file__).resolve().parent
RUN_TOP = 'Sklansky_4bit_Routed'
CANDIDATE = 'Sklansky_4bit_Candidate'
RC_DEFAULT = Path('/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc')
INPUT_FILES = [f'{c}.mag' for c in CELL_NAMES] + [
    TOP + '.mag', 'placement_map.csv', 'Sklansky_4bit_Signal_Routes.net',
]
GRID = 500    # routing trunk positions snapped to 5 um for the supplied placement
CLEARANCE = 30  # conservative 0.30 um static same-layer prefilter (DRC is authoritative)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def atomjson(path: Path, data: dict):
    temp=path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(data, indent=2, sort_keys=True)+'\n')
    temp.replace(path)


def validate_source(root: Path):
    for name in INPUT_FILES:
        if not (root/name).is_file():
            raise ValueError(f'Missing required input {root/name}')
    with (root/'placement_map.csv').open(newline='') as f:
        rows=list(csv.DictReader(f))
    if len(rows) != 22 or len({r['magic_instance'] for r in rows}) != 22:
        raise ValueError('The placement CSV must have exactly 22 unique gate instances')
    placements=read_placement(root/(TOP+'.mag'))
    cells={name:read_layout(root/(name+'.mag')) for name in CELL_NAMES}
    nets=signal_nets(rows, placements, cells)
    if set(placements) != {r['magic_instance'] for r in rows}:
        raise ValueError('Gate instance names in Magic and placement CSV differ')
    for inst, gate in placements.items():
        expected=next(r['cell'] for r in rows if r['magic_instance']==inst)
        if gate.cell != expected:
            raise ValueError(f'Magic cell mismatch for {inst}: {gate.cell} != {expected}')
    expected_groups={frozenset(f'{t.inst}/{t.pin}' for t in terminals)
                     for terminals in nets.values() if len(terminals)>1}
    actual_groups=set()
    g=[]
    for line in (root/'Sklansky_4bit_Signal_Routes.net').read_text().splitlines()+['']:
        v=line.strip()
        if not v or v.lower()=='netlist file':
            if g:
                actual_groups.add(frozenset(g));g=[]
        else:
            if not re.fullmatch(r'[A-Za-z0-9_]+/[ABY]',v):
                raise ValueError(f'Unexpected terminal syntax in netlist: {v}')
            g.append(v)
    if actual_groups != expected_groups:
        raise ValueError('Magic routing netlist does not match placement CSV connectivity')
    if len(actual_groups)!=25:
        raise ValueError(f'Expected 25 multi-terminal signal groups, got {len(actual_groups)}')
    routed=[n for n,tt in nets.items() if len(tt)>1 and sum(t.pin=='Y' for t in tt)==1]
    if len(routed)!=17:
        raise ValueError(f'Expected 17 internally driven multi-terminal nets, got {len(routed)}')
    if 'G0' not in routed:
        raise ValueError('Expected demonstrated G0 net to exist')
    # Repeatable processing order, keeping G0 first for easy comparison with
    # the user's already validated single-net trial.
    rest=sorted((n for n in routed if n!='G0'), key=lambda n: (
        max(t.x for t in nets[n])-min(t.x for t in nets[n])+
        (max(t.y for t in nets[n])-min(t.y for t in nets[n])),len(nets[n]),n))
    return rows, placements, nets, ['G0']+rest


@dataclass(frozen=True)
class CandidateSettings:
    trunk_x: int
    y_shift: int = 0


def trunk_options(points:list[Terminal]):
    xs=[p.x for p in points]
    center=round((min(xs)+max(xs))/(2*GRID))*GRID
    # Interleave Y-shift variations with alternative trunk positions, rather
    # than trying 30 trunks on a congested horizontal track first.
    radii=[0]
    for k in range(1,35):
        radii.extend([k,-k])
    shifts=[0,300,-300,600,-600,1000,-1000,1500,-1500]
    for rad in radii:
        for dy in shifts:
            yield CandidateSettings(center+rad*GRID,dy)


def rect(x1:int,y1:int,x2:int,y2:int):
    if x1>=x2 or y1>=y2:
        raise ValueError(f'Invalid rectangle: {x1,y1,x2,y2}')
    return (x1,y1,x2,y2)


def segment(x1,y1,x2,y2,half):
    if x1!=x2 and y1!=y2:
        raise ValueError('Router attempted non-Manhattan segment')
    return rect(min(x1,x2)-half,min(y1,y2)-half,max(x1,x2)+half,max(y1,y2)+half)


def square(x,y,half):
    return rect(x-half,y-half,x+half,y+half)


def paint_route(net:str,points:list[Terminal],settings:CandidateSettings):
    """Generate a tee-like Metal2-branch/Metal3-trunk candidate.

    Attempts are verified by Magic and extracted connectivity before use.
    This is an adaptive channel/offset search, not obstacle-aware A*.
    """
    shapes={}
    commands=['# Experimental incremental routing: a candidate until proven by DRC + extraction.',
              f'# Net: {net}; x={settings.trunk_x/SCALE:.2f}um; branch shift={settings.y_shift/SCALE:.2f}um',
              f'load {RUN_TOP}', 'select top cell',
              f'puts "CANDIDATE_START: {net}"']
    def put(layer, box):
        shapes.setdefault(layer,[]).append(box)
        commands.extend(boxpaint(box,layer))
    bx=settings.trunk_x
    track_ys=[]
    for p in points:
        y=p.y+settings.y_shift
        track_ys.append(y)
        commands.append(f'# terminal {p.inst}/{p.pin} on {p.layer}')
        # Contact surround recipe shared by internal and I/O routing.
        # Saved candidates must still pass forced full-area DRC + extraction.
        for layer,half in terminal_escape_layers(p.layer):
            put(layer,square(p.x,p.y,half))
        if settings.y_shift:
            put('metal2',segment(p.x,p.y,p.x,y,10))
        put('metal2',segment(p.x,y,bx,y,10))
        put('metal2',square(bx,y,27))
        put('via2',square(bx,y,20))
        put('metal3',square(bx,y,27))
    put('metal3',segment(bx,min(track_ys),bx,max(track_ys),15))
    commands += [f'save {CANDIDATE}', f'puts "CANDIDATE_SAVED: {net}"', 'quit -noprompt']
    return '\n'.join(commands)+'\n',shapes


def nearby(a,b,margin:int=CLEARANCE):
    return (a[0] < b[2]+margin and b[0] < a[2]+margin and
            a[1] < b[3]+margin and b[1] < a[3]+margin)


def statically_blocked(shapes, old_shapes):
    for layer in ('metal2','metal3'):
        for box in shapes.get(layer,()):
            for earlier in old_shapes.get(layer,()):
                if nearby(box,earlier):
                    return f'{layer}: new route too close to previously accepted metal'
    return None


def run_magic(work: Path, script:str, logfile:Path, magic:str, rc:Path,timeout:int):
    with logfile.open('w') as out:
        try:
            proc=subprocess.run([magic,'-dnull','-noconsole','-rcfile',str(rc)],
                                input=script,cwd=work,text=True,stdout=out,
                                stderr=subprocess.STDOUT,timeout=timeout,check=False)
            return proc.returncode
        except subprocess.TimeoutExpired:
            out.write('\nMAGIC_TIMEOUT\n')
            return 124


def audit_magic(work:Path, cell:str, outprefix:str, magic:str,rc:Path,timeout:int):
    """Fresh Magic session after save; extracts and verifies actual saved geometry."""
    spice=work/(outprefix+'.spice')
    log=work/(outprefix+'.log')
    # NOTE: extraction is deliberately on a fresh load (not the construction
    # session); the old single-net run showed a misleading immediate DRC 62
    # while reloading the exact saved geometry returned 0.
    script='\n'.join([
        f'load {cell}', 'select top cell', 'expand',
        'drc style drc(full)',
        'box values -500um -200um 1400um 1100um', 'drc check', 'drc catchup',
        'set issues [drc list count total]', 'puts "FRESH_DRC_ERRORS: $issues"',
        'if {$issues == 0} {',
        '  extract all', '  ext2spice lvs',
        f'  ext2spice -o {spice.relative_to(work).as_posix()}',
        '  puts "EXTRACTION_COMPLETED"',
        '}', 'quit -noprompt', ''
    ])
    rcnum=run_magic(work,script,log,magic,rc,timeout)
    data=log.read_text(errors='replace')
    match=re.search(r'FRESH_DRC_ERRORS:\s*(\d+)',data)
    drc=int(match.group(1)) if match else None
    return {'magic_return_code':rcnum,'drc_errors':drc,
            'spice_file':spice.name if spice.is_file() else None,
            'extraction_completed':'EXTRACTION_COMPLETED' in data,
            'audit_log':log.name}


def new_run_dir(path:Path):
    path.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
    for n in range(100):
        dest=path/(f'batch_{stamp}' if n==0 else f'batch_{stamp}_{n}')
        if not dest.exists():
            dest.mkdir()
            return dest
    raise RuntimeError('Cannot allocate unique run directory')


def prepare_workspace(args, source, rows, all_nets, order):
    if args.resume:
        out=args.resume.resolve()
        progress_path=out/'progress.json'
        if not progress_path.exists():
            raise ValueError(f'No progress.json at --resume {out}')
        progress=json.loads(progress_path.read_text())
        for name,h in progress['source_sha256'].items():
            if digest(source/name)!=h or digest(out/name)!=h:
                raise ValueError(f'{name} changed since run created; refusing unsafe resume')
        if not (out/(RUN_TOP+'.mag')).is_file():
            raise ValueError('Saved routed checkpoint missing')
        return out, progress
    out=new_run_dir(args.output.resolve())
    for name in INPUT_FILES:
        shutil.copy2(source/name,out/name)
    shutil.copy2(source/(TOP+'.mag'),out/(RUN_TOP+'.mag'))
    (out/'attempt_logs').mkdir()
    (out/'checkpoints').mkdir()
    progress={
        'created':datetime.now().isoformat(timespec='seconds'),
        'status':'PREPARED_ONLY',
        'accepted':[], 'failed':{}, 'candidate_cursor':{},
        'order':order,
        'source_sha256':{n:digest(source/n) for n in INPUT_FILES},
        'placement_instances':22,
        'multi_terminal_signal_nets':25,
        'internally_driven_nets':len(order),
        'external_inputs_routed':False,
        'top_level_outputs_routed':False,
        'power_routed':False,
        'full_adder_lvs_passed':False,
        'note':'DRC plus signal-net extraction are incremental checks, not complete LVS.'
    }
    if args.seed_g0:
        seed=args.seed_g0.resolve()
        if not seed.is_file():
            raise ValueError(f'Seed file not found: {seed}')
        actual=read_placement(seed)
        expected=read_placement(source/(TOP+'.mag'))
        if actual!=expected:
            raise ValueError('Seed G0 layout does not preserve all 22 exact source instances')
        shutil.copy2(seed,out/(RUN_TOP+'.mag'))
        progress['seed_g0_source']=str(seed)
        progress['seed_g0_requires_fresh_validation']=True
    atomjson(out/'progress.json',progress)
    return out,progress


def route_one_net(work:Path,net:str,terminals,committed,rows,magic,rc,args,progress):
    attempted=0
    start=progress['candidate_cursor'].get(net,0)
    seen=set()
    summary=Counter()
    trials=[]
    old_shapes=read_layout(work/(RUN_TOP+'.mag'))[1]
    for index,settings in enumerate(trunk_options(terminals)):
        if index < start:
            continue
        if attempted >= args.max_candidates:
            break
        signature=(settings.trunk_x,settings.y_shift)
        if signature in seen:
            continue
        seen.add(signature)
        progress['candidate_cursor'][net]=index+1
        tcl,shapes=paint_route(net,terminals,settings)
        prefilter=statically_blocked(shapes,old_shapes)
        if prefilter:
            summary['static_collision']+=1
            continue
        attempted+=1
        tag=re.sub('[^A-Za-z0-9_]+','_',net)
        prefix=f'{tag}_{index:03d}'
        logs=work/'attempt_logs'
        tclfile=logs/(prefix+'.tcl')
        genlog=logs/(prefix+'.generate.log')
        tclfile.write_text(tcl)
        (work/(CANDIDATE+'.mag')).unlink(missing_ok=True)
        ret=run_magic(work,tcl,genlog,magic,rc,args.timeout)
        if ret or not (work/(CANDIDATE+'.mag')).is_file():
            summary['magic_generation_failed']+=1
            trials.append({'candidate':index,'reason':'Magic generation failed','return_code':ret})
            continue
        if read_placement(work/(CANDIDATE+'.mag')) != read_placement(work/(TOP+'.mag')):
            summary['gate_placement_changed']+=1
            trials.append({'candidate':index,'reason':'Saved candidate changed a gate placement'})
            continue
        new_shapes=read_layout(work/(CANDIDATE+'.mag'))[1]
        if len(new_shapes.get('metal2',()))<=len(old_shapes.get('metal2',())) or \
           len(new_shapes.get('metal3',()))<=len(old_shapes.get('metal3',())):
            summary['no_saved_signal_metal']+=1
            trials.append({'candidate':index,'reason':'Candidate saved no additional Metal2/Metal3'})
            continue
        audit=audit_magic(work,CANDIDATE,str(Path('attempt_logs')/(prefix+'.audit')),
                          magic,rc,args.timeout)
        if audit['magic_return_code'] or audit['drc_errors']!=0 or not audit['extraction_completed']:
            summary['drc_or_extraction_failed']+=1
            trials.append({'candidate':index,'reason':'Fresh Magic DRC/extraction failed',
                           'drc':audit['drc_errors'],'return_code':audit['magic_return_code']})
            continue
        sp=work/(str(Path('attempt_logs')/(prefix+'.audit'))+'.spice')
        if not sp.is_file():
            summary['spice_missing']+=1
            continue
        electrical=check(sp,rows,[*committed,net])
        if not electrical['passed']:
            summary['connectivity_or_short_failed']+=1
            sample={key:electrical[key][:2] for key in ('shorts','opens','power_shorts','missing')}
            trials.append({'candidate':index,'reason':'Net opens/shorts on extraction',
                           'detail':sample})
            continue
        # Exact source gates are NEVER overwritten. Every accepted checkpoint
        # is an isolated top layout inside this run directory.
        shutil.copy2(work/(CANDIDATE+'.mag'),work/(RUN_TOP+'.mag'))
        checkpoint=work/'checkpoints'/f'after_{len(committed)+1:02d}_{tag}.mag'
        shutil.copy2(work/(RUN_TOP+'.mag'),checkpoint)
        result={'net':net,'candidate':index,'x_um':settings.trunk_x/SCALE,
                'branch_shift_um':settings.y_shift/SCALE,
                'drc_errors':0,'electrical':electrical,
                'checkpoint':str(checkpoint.relative_to(work)),
                'magic_candidates_run':attempted,'filtered':dict(summary)}
        atomjson(logs/(prefix+'.accepted.json'),result)
        (work/(CANDIDATE+'.mag')).unlink(missing_ok=True)
        return result
    (work/(CANDIDATE+'.mag')).unlink(missing_ok=True)
    return {'net':net,'status':'UNROUTED','magic_candidates_run':attempted,
            'filtered':dict(summary),'last_trials':trials[-3:],
            'reason':'No DRC-clean + electrically correct route found within search budget'}


def main(argv=None):
    ap=argparse.ArgumentParser(description='Incremental, verified internal-net routing on the 22-gate 4-bit Sklansky')
    ap.add_argument('--input',type=Path,default=HERE/'input',help='Verified Magic layouts and placement/netlist')
    ap.add_argument('--output',type=Path,default=HERE/'runs',help='Isolated batch run base directory')
    ap.add_argument('--prepare',action='store_true',help='Only generate routing plan; do not invoke Magic')
    ap.add_argument('--execute',action='store_true',help='Run Magic, DRC, extraction, and rollback checks')
    ap.add_argument('--seed-g0',type=Path,help='Existing DRC/extraction-verified G0 trial .mag: recheck from scratch')
    ap.add_argument('--resume',type=Path,help='Existing batch run directory to resume')
    ap.add_argument('--max-nets',type=int,default=3,help='Additional internal nets to try this invocation (default 3)')
    ap.add_argument('--max-candidates',type=int,default=16,help='Maximum Magic attempts per net (default 16)')
    ap.add_argument('--timeout',type=int,default=120,help='Max seconds per individual Magic subprocess')
    ap.add_argument('--magicrc',type=Path,default=RC_DEFAULT)
    args=ap.parse_args(argv)
    if args.prepare==args.execute:
        ap.error('Choose exactly one of --prepare or --execute')
    if args.max_nets<0 or args.max_candidates<1 or args.timeout<1:
        ap.error('max-nets >= 0, max-candidates >= 1, timeout >= 1 are required')
    if args.seed_g0 and (not args.execute or args.resume):
        ap.error('--seed-g0 requires a new --execute run (not --prepare or --resume)')
    try:
        source=args.input.resolve()
        rows, placements, nets, order=validate_source(source)
        magic=shutil.which('magic') if args.execute else None
        rc=args.magicrc.resolve()
        if args.execute and (not magic or not rc.is_file()):
            raise ValueError('Run --execute inside Docker with magic installed and sky130A.magicrc accessible')
        out,progress=prepare_workspace(args,source,rows,nets,order)
        print(f'RUN: {out}',flush=True)
        print(f'INPUTS: 22 named gates, 25 multi-terminal signal nets; 17 driven internal nets',flush=True)
        print('SCOPE: no VDD/GND, external input or top-level output routing; no full-adder LVS.',flush=True)
        if args.prepare:
            (out/'route_plan.json').write_text(json.dumps({
                'order':order,
                'terminal_count':{n:len(nets[n]) for n in order},
                'external_input_nets':['A0','B0','A1','B1','A2','B2','A3','B3'],
                'power_and_external_IO':'NOT ROUTED',
                'candidate_description':'Metal2 branches, Metal3 trunks, multiple trunk/offset trials; all candidates unverified until Magic extraction'
            },indent=2)+'\n')
            if order:
                tcl,_=paint_route(order[0],nets[order[0]],next(trunk_options(nets[order[0]])))
                (out/'preview_G0.tcl').write_text(tcl)
            print('PREPARED ONLY. Inspect route_plan.json / preview_G0.tcl; no routing applied.')
            return 0
        # Validate current accepted seed/checkpoint before building additional nets.
        current=read_placement(out/(RUN_TOP+'.mag'))
        if current!=placements:
            raise ValueError('Saved top-level checkpoint changed the verified 22 gate placements')
        expected=list(progress['accepted'])
        if progress.get('seed_g0_requires_fresh_validation'):
            expected=['G0']
        elif not progress['accepted'] and not args.seed_g0:
            expected=[]
        baseline=audit_magic(out,RUN_TOP,'baseline_fresh',magic,rc,args.timeout)
        if baseline['magic_return_code'] or baseline['drc_errors']!=0 or not baseline['extraction_completed']:
            raise ValueError(f'Input/checkpoint fails fresh Magic DRC/extraction; see {out/"baseline_fresh.log"}: {baseline}')
        baseline_electrical=check(out/'baseline_fresh.spice',rows,expected)
        if not baseline_electrical['passed']:
            raise ValueError(f'Existing/seed routed layout has opens or unintended shorts: {baseline_electrical}')
        if progress.get('seed_g0_requires_fresh_validation'):
            progress['accepted']=['G0']
            progress['seed_g0_requires_fresh_validation']=False
            (out/'checkpoints'/'after_01_G0.mag').write_bytes((out/(RUN_TOP+'.mag')).read_bytes())
            progress['seed_g0_revalidated']=True
            atomjson(out/'progress.json',progress)
            print('SEED G0: PASS fresh DRC + all three extracted terminals + short audit',flush=True)
        print(f'BASELINE: DRC 0; extracted nets verified: {len(expected)}',flush=True)
        count=0
        for net in order:
            if net in progress['accepted']:
                continue
            if count >= args.max_nets:
                break
            count+=1
            print(f'ROUTING {net}: {len(nets[net])} terminals',flush=True)
            result=route_one_net(out,net,nets[net],list(progress['accepted']),rows,
                                 magic,rc,args,progress)
            if result.get('status')=='UNROUTED':
                progress['failed'][net]=result
                print(f'  UNROUTED: {result["magic_candidates_run"]} candidate(s) tested; last reason: {result["reason"]}',flush=True)
            else:
                progress['accepted'].append(net)
                progress['failed'].pop(net,None)
                progress.setdefault('success',{})[net]={k:result[k] for k in
                    ('candidate','x_um','branch_shift_um','checkpoint','magic_candidates_run')}
                print(f'  PASS: DRC=0, intended terminals connected, no cross-net shorts ({len(progress["accepted"])}/17)',flush=True)
            progress['status']='PARTIAL_INTERNAL_ROUTING_NOT_FULL_LVS'
            progress['last_modified']=datetime.now().isoformat(timespec='seconds')
            atomjson(out/'progress.json',progress)
        remaining=[n for n in order if n not in progress['accepted']]
        progress['remaining']=remaining
        progress['status']='ALL_17_INTERNAL_SIGNAL_NETS_VERIFIED' if not remaining else 'PARTIAL_INTERNAL_ROUTING_NOT_FULL_LVS'
        atomjson(out/'progress.json',progress)
        print(f'RESULT: {len(progress["accepted"])}/17 driven signal nets verified; {len(remaining)} remain.',flush=True)
        print(f'LAYOUT: {out/(RUN_TOP+".mag")}',flush=True)
        print(f'REPORT: {out/"progress.json"}',flush=True)
        print('Even 17/17 is NOT finished routing: input ports, output ports, VDD/GND, full LVS remain.',flush=True)
        return 0 if not progress['failed'] else 6
    except (OSError,ValueError,KeyError,csv.Error,json.JSONDecodeError) as ex:
        print(f'ERROR: {ex}',file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())
