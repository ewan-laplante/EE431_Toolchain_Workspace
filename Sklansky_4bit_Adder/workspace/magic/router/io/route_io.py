#!/usr/bin/env python3
"""Add Magic metal3 operand-input and adder-output ports to a 17-net Sklansky seed.

Each proposed addition is tested by fresh Magic full DRC and extraction. It is
committed only when the saved conductive top-level port is present, is attached
to the correct gate terminal(s), and no distinct logic nets have merged.
This does not route power or constitute whole-adder LVS.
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

from layout_data import CELL_NAMES, TOP, SCALE, read_placement, read_layout, signal_nets, boxpaint
# Direct script execution also needs the shared module in magic/router/.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from contact_recipe import terminal_escape_layers
from spice_check import check, parse_spice, logical_pins

HERE=Path(__file__).resolve().parent
RC_DEFAULT=Path('/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc')
RUN_TOP='Sklansky_4bit_IO_Routed'
CANDIDATE='Sklansky_4bit_IO_Candidate'
INPUTS=[f'{n}.mag' for n in CELL_NAMES]+[TOP+'.mag','placement_map.csv','Sklansky_4bit_Signal_Routes.net']
IN_ORDER=['A0','B0','A1','B1','A2','B2','A3','B3']
OUT_ORDER=['S0','S1','S2','S3','Cout']
IO_ORDER=IN_ORDER+OUT_ORDER
OUTPUT_GATE={'S0':'S0','S1':'S1','S2':'S2','S3':'S3','Cout':'G3_0'}
LOGIC_OUT={'S0':'S0','S1':'S1','S2':'S2','S3':'S3','Cout':'G3_0'}
INTERNAL=17


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def atomic_json(p,d):
    tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(d,sort_keys=True,indent=2)+'\n');tmp.replace(p)
def rect(x1,y1,x2,y2):
    if x1>=x2 or y1>=y2: raise ValueError(f'Invalid rectangle: {x1,y1,x2,y2}')
    return (x1,y1,x2,y2)
def square(x,y,half): return rect(x-half,y-half,x+half,y+half)
def segment(x1,y1,x2,y2,half):
    if x1!=x2 and y1!=y2: raise ValueError('Non-Manhattan segment')
    return rect(min(x1,x2)-half,min(y1,y2)-half,max(x1,x2)+half,max(y1,y2)+half)


def load_source(seed):
    if not seed.is_dir(): raise ValueError(f'Seed run directory missing: {seed}')
    progress_file=seed/'progress.json'
    if not progress_file.is_file(): raise ValueError('Source has no progress.json')
    prog=json.loads(progress_file.read_text())
    if set(prog.get('accepted',[]))!=EXPECTED_INTERNAL:
        raise ValueError('Seed is not the fully routed 17-internal-net checkpoint')
    if prog.get('failed') or prog.get('remaining'):
        raise ValueError('Seed routing progress still lists failures or remaining internal nets')
    for name in INPUTS+[ 'Sklansky_4bit_Routed.mag']:
        if not (seed/name).is_file(): raise ValueError(f'Missing seed file: {seed/name}')
    src=HERE/'input'
    for name in INPUTS:
        if sha(src/name)!=sha(seed/name):
            raise ValueError(f'Seed library differs from verified package input: {name}')
    if read_placement(seed/'Sklansky_4bit_Routed.mag')!=read_placement(src/(TOP+'.mag')):
        raise ValueError('Seed top-level placement was changed')
    if prog.get('placement_instances')!=22:
        raise ValueError('Seed must have 22 instances')
    with (src/'placement_map.csv').open(newline='') as f:
        rows=list(csv.DictReader(f))
    placements=read_placement(src/(TOP+'.mag'))
    cells={n:read_layout(src/(n+'.mag')) for n in CELL_NAMES}
    nets=signal_nets(rows,placements,cells)
    if len(rows)!=22 or len(placements)!=22:
        raise ValueError('Invalid 22-gate source')
    if set(IN_ORDER)&set(n for n,ts in nets.items() if any(t.pin=='Y' for t in ts)):
        raise ValueError('Operand input driven by internal gate?')
    for name in IN_ORDER:
        if len(nets[name])!=2: raise ValueError(f'Unexpected count for {name}: {len(nets[name])}')
    for name,gate in OUTPUT_GATE.items():
        if len([t for t in nets[LOGIC_OUT[name]] if t.inst==gate and t.pin=='Y'])!=1:
            raise ValueError(f'Output source not uniquely identified: {name}/{gate}')
    return rows,nets,prog


def io_variations(name,netpoints):
    """Candidate x tracks in Magic file units (100 per um).

    Input trunks lie to the left of the placement, output trunks lie above it.
    Both avoid moving any of the 22 gate instances. Neighboring output labels
    use distinct nominal x positions. Trial acceptance relies on fresh DRC.
    """
    shifts=[0,500,-500,1000,-1000,2000,-2000,4000,-4000]
    if name in IN_ORDER:
        base=-9000-700*IN_ORDER.index(name)
        for offset in shifts:
            for dy in (0,200,-200,500,-500):
                yield base+offset,dy,None
    else:
        pt=netpoints[0]
        base=(round(pt.x/500)*500)+5500
        # Distinct output pads lie above the placed cells.
        ybase=81500+1200*OUT_ORDER.index(name)
        for offset in shifts:
            for dy in (0,300,700,1500,-300):
                yield base+offset,dy,ybase


def paint_candidate(name,pts,trunk,dy,pady,port_index):
    """Metal2 fanouts to Metal3 trunk with an electrical top-level port.

    Correctness is *not* presumed; Magic's full DRC and ext2spice are required.
    """
    cmd=[f'# Input/output port {name}, trial x={trunk/SCALE:.3f}um',
         f'load {RUN_TOP}', 'select top cell',f'puts "IO_START {name}"']
    shapes={}
    def put(layer,rc):
        shapes.setdefault(layer,[]).append(rc)
        cmd.extend(boxpaint(rc,layer))
    ys=[]
    for p in pts:
        y=p.y+dy
        ys.append(y)
        cmd.append(f'# Gate terminal {p.inst}/{p.pin} (on {p.layer})')
        # Contact surround recipe shared by internal and I/O routing.
        # Saved candidates must still pass forced full-area DRC + extraction.
        for layer,half in terminal_escape_layers(p.layer):
            put(layer,square(p.x,p.y,half))
        if dy:put('metal2',segment(p.x,p.y,p.x,y,10))
        put('metal2',segment(p.x,y,trunk,y,10))
        put('metal2',square(trunk,y,27))
        put('via2',square(trunk,y,20))
        put('metal3',square(trunk,y,27))
    if pady is None:
        # Inputs: pad in free left channel on Metal3 trunk.
        pad_y=(min(ys)+max(ys))//2
    else:
        # Outputs: pad above every placed gate, attached through a vertical M3 segment.
        pad_y=pady
    put('metal3',segment(trunk,min([pad_y]+ys),trunk,max([pad_y]+ys),15))
    # A larger exposed metal3 landing area to which the Magic port is attached.
    put('metal3',square(trunk,pad_y,65))
    # Use a small selection box inside exactly one Metal3 net, not near via2.
    cmd+=boxpaint(square(trunk,pad_y,10),'metal3')[:-1]  # box only
    cmd.append(f'label {name} center metal3')
    direction='w' if name in IN_ORDER else 'n'
    usage='input' if name in IN_ORDER else 'output'
    cmd.append(f'port {name} make {port_index} {direction}')
    cmd.append(f'port {name} class {usage}')
    cmd.append(f'port {name} use signal')
    cmd += [f'save {CANDIDATE}',f'puts "IO_SAVED {name}"','quit -noprompt']
    return '\n'.join(cmd)+'\n',shapes,(trunk,pad_y)


def magic(work,script,log,executable,rc,timeout):
    with log.open('w') as file:
        try:
            p=subprocess.run([executable,'-dnull','-noconsole','-rcfile',str(rc)],
                input=script,cwd=work,text=True,stdout=file,stderr=subprocess.STDOUT,
                timeout=timeout,check=False)
            return p.returncode
        except subprocess.TimeoutExpired:
            file.write('\nTIMEOUT\n');return 124


def audit(work,cell,prefix,executable,rc,timeout):
    spice=prefix+'.spice'; log=work/(prefix+'.log')
    script='\n'.join([f'load {cell}','select top cell','expand',
        'drc style drc(full)',
        'box values -500um -200um 1400um 1100um','drc check','drc catchup',
        # Some Magic 8.3 builds return an empty Tcl result for a successful
        # `port check` (including before any top-level ports exist).  Treat an
        # empty result as zero, but never swallow Tcl errors or nonnumeric data.
        # Physical port declaration and extracted-SPICE port uniqueness are
        # verified separately for each committed candidate.
        'set pc_status [catch {port check} pc_value]',
        'if {$pc_status != 0} {',
        '  puts "PORT_CHECK_ERRORS: -1"',
        '  puts "PORT_CHECK_DIAGNOSTIC: $pc_value"',
        '} elseif {$pc_value eq ""} {',
        '  puts "PORT_CHECK_ERRORS: 0"',
        '  puts "PORT_CHECK_INFO: Magic returned an empty result"',
        '} elseif {[string is integer -strict $pc_value]} {',
        '  puts "PORT_CHECK_ERRORS: $pc_value"',
        '} else {',
        '  puts "PORT_CHECK_ERRORS: -1"',
        '  puts "PORT_CHECK_DIAGNOSTIC: Unexpected result: $pc_value"',
        '}',
        'set n [drc list count total]','puts "DRC_COUNT: $n"',
        'if {$n == 0} {',
        '  extract all','  ext2spice lvs',
        f'  ext2spice -o {spice}',
        '  puts "EXT_COMPLETE"',
        '}', 'quit -noprompt',''])
    status=magic(work,script,log,executable,rc,timeout)
    raw=log.read_text(errors='replace')
    m=re.search(r'DRC_COUNT:\s*(\d+)',raw)
    q=re.search(r'PORT_CHECK_ERRORS:\s*(-?\d+)',raw)
    return {'exit':status,'drc':int(m.group(1)) if m else None,
            'port_check_errors':int(q.group(1)) if q else None,
            'spice':work/spice if (work/spice).is_file() else None,
            'extracted':'EXT_COMPLETE' in raw}


def declared_ports(path):
    """Inspect actual .mag labels followed by the Magic port definition."""
    d={}; prev=None
    for line in path.read_text().splitlines():
        bits=line.split()
        if bits[:1]==['rlabel'] and len(bits)>=8:
            if bits[1]=='metal3': prev=bits[-1]
            else: prev=None
        elif bits[:1]==['port'] and prev:
            d[prev]=bits[1:];prev=None
        elif bits and bits[0]!='port':prev=None
    return d


def validate_extraction(spice,top,rows,nets,accepted):
    """Validate 17 internal nets, completed input fanouts, and physical top ports."""
    coupled=EXPECTED_INTERNAL | set(x for x in accepted if x in IN_ORDER)
    gate_report=check(spice,rows,list(coupled))
    issues=[]
    if not gate_report['passed']:
        issues.append({'gate_signal_checks':{k:gate_report[k][:2] for k in
                ('missing','opens','shorts','power_shorts')}})
    nodes,missing=parse_spice(spice,{r['magic_instance'].lower() for r in rows})
    if missing:issues.append({'missing_extracted_instances':missing[:3]})
    content=spice.read_text(errors='replace')
    # After declaring a top-level Magic port, ext2spice should emit a matching
    # subcircuit signature. Names on that signature are actual physical nets.
    words=[]
    for line in content.splitlines():
        clean=line.strip()
        if clean.startswith('+') and words:
            words[-1]+=' '+clean[1:].strip()
        elif clean:words.append(clean)
    signature=None
    for line in words:
        a=line.split()
        if len(a)>=2 and a[0].lower()=='.subckt' and a[1].lower()==top.lower():
            signature=a[2:]
            break
    if accepted and not signature:
        issues.append({'no_top_level_subckt':top})
        signature=[]
    topnames=[p.lower() for p in signature or []]
    for name in accepted:
        if name.lower() not in topnames:
            issues.append({'port_absent_from_subckt':name})
            continue
        if topnames.count(name.lower())!=1:
            issues.append({'port_not_unique':name})
        gate=OUTPUT_GATE.get(name)
        wanted=[(gate.lower(),'y')] if gate else [
            (t.inst.lower(),t.pin.lower()) for t in nets[name]]
        observed=[nodes.get(k) for k in wanted]
        if any(x is None for x in observed) or set(observed)!={name.lower()}:
            issues.append({'port_not_connected_to_correct_terminal':name,
                           'gate_terminals':wanted,'nodes':observed})
    return {'passed':not issues,'issues':issues,
            'internal_nets_reverified':INTERNAL,
            'operand_input_fanouts_connected':len([i for i in accepted if i in IN_ORDER]),
            'physical_ports_checked':accepted,
            'scope':'Top-level signal I/O and internal gate connectivity only, not power/LVS'}


def new_run_folder(base):
    base.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
    for k in range(100):
        p=base/('io_'+stamp+(f'_{k}' if k else ''))
        if not p.exists():p.mkdir();return p
    raise ValueError('Unable to allocate unique run')


def init_run(seed,args):
    rows,nets,prog=load_source(seed)
    if args.resume:
        out=args.resume.resolve()
        state=out/'io_progress.json'
        if not state.is_file():raise ValueError('Resume target does not have io_progress.json')
        status=json.loads(state.read_text())
        if status.get('seed_sha256')!=sha(seed/'Sklansky_4bit_Routed.mag'):
            raise ValueError('Original source checkpoint changed since I/O routing started')
        if status.get('seed_path')!=str(seed):
            raise ValueError('Wrong seed passed for this I/O run')
        for n in INPUTS:
            if sha(out/n)!=sha(HERE/'input'/n):raise ValueError(f'Run source altered: {n}')
        if not (out/(RUN_TOP+'.mag')).is_file():raise ValueError('Missing I/O checkpoint')
    else:
        out=new_run_folder(args.output.resolve())
        for n in INPUTS:shutil.copy2(HERE/'input'/n,out/n)
        shutil.copy2(seed/'Sklansky_4bit_Routed.mag',out/(RUN_TOP+'.mag'))
        (out/'trials').mkdir();(out/'checkpoints').mkdir()
        status={'created':datetime.now().isoformat(timespec='seconds'),
                'seed_path':str(seed),
                'seed_sha256':sha(seed/'Sklansky_4bit_Routed.mag'),
                'status':'PREPARED_NO_IO',
                'accepted_ports':[], 'failed':{}, 'cursor':{},
                'original_gate_instances':22,'internal_signal_nets_verified':17,
                'expected_input_ports':IN_ORDER,
                'expected_output_ports':OUT_ORDER,
                'power_routed':False,'full_lvs_passed':False,
                'note':'No VDD/GND routing. Fresh DRC/extracted signal port checks are not LVS.'}
        atomic_json(out/'io_progress.json',status)
    return out,status,rows,nets


def attempt_port(work,name,rows,nets,approved,status,args,exe,rc):
    pts=[t for t in nets[name] if t.pin in ('A','B')] if name in IN_ORDER else [
        t for t in nets[LOGIC_OUT[name]] if t.inst==OUTPUT_GATE[name] and t.pin=='Y']
    cursor=status['cursor'].get(name,0)
    failures=Counter();attempted=0;last=[]
    for i,(trunk,dy,pady) in enumerate(io_variations(name,pts)):
        if i<cursor:continue
        if attempted>=args.max_candidates:break
        status['cursor'][name]=i+1
        attempted+=1
        idx=IO_ORDER.index(name)+1
        tcl,shapes,(px,py)=paint_candidate(name,pts,trunk,dy,pady,idx)
        key=f'{name}_{i:04d}'
        (work/'trials'/(key+'.tcl')).write_text(tcl)
        (work/(CANDIDATE+'.mag')).unlink(missing_ok=True)
        code=magic(work,tcl,work/'trials'/(key+'.create.log'),exe,rc,args.timeout)
        if code or not (work/(CANDIDATE+'.mag')).is_file():
            failures['magic_generation_failed']+=1
            last.append({'index':i,'failure':'Magic did not save candidate','exit':code})
            continue
        if read_placement(work/(CANDIDATE+'.mag'))!=read_placement(work/(TOP+'.mag')):
            failures['gate_placement_changed']+=1
            last.append({'index':i,'failure':'Modified gate positions'})
            continue
        physical_ports=declared_ports(work/(CANDIDATE+'.mag'))
        if not all(n in physical_ports for n in approved+[name]):
            failures['port_declarations_missing']+=1
            last.append({'index':i,'failure':'Expected physical Magic port labels absent',
                         'found':sorted(physical_ports)})
            continue
        audit_result=audit(work,CANDIDATE,'trials/'+key+'.audit',exe,rc,args.timeout)
        if (audit_result['exit'] or audit_result['drc']!=0 or
            audit_result['port_check_errors']!=0 or not audit_result['extracted']):
            failures['drc_or_extraction_failed']+=1
            last.append({'index':i,'failure':'Fresh DRC or extraction failed',
                         'drc':audit_result['drc'],'port_errors':audit_result['port_check_errors'],
                         'exit':audit_result['exit']})
            continue
        report=validate_extraction(audit_result['spice'],CANDIDATE,rows,nets,approved+[name])
        if not report['passed']:
            failures['port_or_signal_connectivity_failed']+=1
            last.append({'index':i,'failure':'Extracted port connection invalid',
                         'first_issues':report['issues'][:2]})
            continue
        shutil.copy2(work/(CANDIDATE+'.mag'),work/(RUN_TOP+'.mag'))
        checkpoint=work/'checkpoints'/f'after_{len(approved)+1:02d}_{name}.mag'
        shutil.copy2(work/(RUN_TOP+'.mag'),checkpoint)
        (work/(CANDIDATE+'.mag')).unlink(missing_ok=True)
        return {'success':True,'candidate':i,'x_um':px/SCALE,
                'y_um':py/SCALE,'checkpoint':str(checkpoint.relative_to(work)),
                'magic_candidates_run':attempted,'failures':dict(failures)}
    (work/(CANDIDATE+'.mag')).unlink(missing_ok=True)
    return {'success':False,'magic_candidates_run':attempted,'failures':dict(failures),
            'last_trials':last[-4:]}


def main(argv=None):
    ap=argparse.ArgumentParser(description='DRC and extracted-connectivity checked Magic I/O port routing')
    ap.add_argument('--seed-run',type=Path,required=True,
                    help='Path to successful Sklansky4IncrementalRouter runs/batch_* directory')
    ap.add_argument('--output',type=Path,default=HERE/'runs')
    ap.add_argument('--resume',type=Path,help='Path to previous Sklansky4IORouter runs/io_* directory')
    group=ap.add_mutually_exclusive_group(required=True)
    group.add_argument('--prepare',action='store_true')
    group.add_argument('--execute',action='store_true')
    ap.add_argument('--max-ports',type=int,default=2,help='Number of new ports this call; default 2')
    ap.add_argument('--max-candidates',type=int,default=24,help='Magic route candidates per port; default 24')
    ap.add_argument('--timeout',type=int,default=120)
    ap.add_argument('--magicrc',type=Path,default=RC_DEFAULT)
    args=ap.parse_args(argv)
    if args.max_ports<0 or args.max_candidates<1 or args.timeout<1:ap.error('Invalid nonpositive limits')
    try:
        seed=args.seed_run.resolve()
        out,status,rows,nets=init_run(seed,args)
        print(f'RUN: {out}',flush=True)
        print('SOURCE: 22 unchanged Magic gate placements; 17/17 internal signal nets accepted.',flush=True)
        print('SCOPE: 8 operand inputs and 5 top-level outputs only; NO POWER OR LVS.',flush=True)
        if args.prepare:
            route_plan={name:{'terminal_count':len(nets[name]) if name in IN_ORDER else 1,
                              'pin_names':[f'{t.inst}/{t.pin}' for t in
                                (nets[name] if name in IN_ORDER else
                                 [t for t in nets[LOGIC_OUT[name]] if t.inst==OUTPUT_GATE[name] and t.pin=='Y'])],
                              'first_candidate':next(io_variations(name,
                               nets[name] if name in IN_ORDER else
                               [t for t in nets[LOGIC_OUT[name]] if t.inst==OUTPUT_GATE[name] and t.pin=='Y']))
                             } for name in IO_ORDER}
            (out/'io_plan.json').write_text(json.dumps(route_plan,indent=2)+'\n')
            print('PREPARED: io_plan.json; no Magic executed. This run can be resumed with --execute --resume.')
            return 0
        exe=shutil.which('magic');rc=args.magicrc.resolve()
        if not exe or not rc.is_file():
            raise ValueError('Magic binary or sky130A.magicrc missing in Docker')
        if read_placement(out/(RUN_TOP+'.mag')) != read_placement(out/(TOP+'.mag')):
            raise ValueError('Gate placements no longer match the verified 22 instances')
        baseline=audit(out,RUN_TOP,'baseline_fresh',exe,rc,args.timeout)
        if (baseline['exit'] or baseline['drc']!=0 or baseline['port_check_errors']!=0
            or not baseline['extracted']):
            raise ValueError(f'Baseline DRC/extraction failed: {baseline}; see baseline_fresh.log')
        accepted=status['accepted_ports']
        previous=validate_extraction(baseline['spice'],RUN_TOP,rows,nets,accepted)
        if not previous['passed']:
            raise ValueError(f'Baseline extracted connectivity or ports invalid: {previous["issues"][:3]}')
        physical=declared_ports(out/(RUN_TOP+'.mag'))
        if any(p not in physical for p in accepted):
            raise ValueError('Baseline saved Magic cell is missing an accepted port declaration')
        print(f'BASELINE: DRC=0; 17 internal nets preserved; {len(accepted)}/13 top-level ports accepted.',flush=True)
        count=0
        for name in IO_ORDER:
            if name in accepted:continue
            if count>=args.max_ports:break
            count+=1
            print(f'ROUTING PORT {name}',flush=True)
            result=attempt_port(out,name,rows,nets,list(accepted),status,args,exe,rc)
            if result['success']:
                accepted.append(name)
                status['failed'].pop(name,None)
                status.setdefault('success',{})[name]={k:v for k,v in result.items() if k!='success'}
                print(f'  PASS: physical port, fresh DRC=0, extracted connectivity ({len(accepted)}/13)',flush=True)
            else:
                status['failed'][name]=result
                print(f'  NOT ROUTED: {result["magic_candidates_run"]} candidates; see trials/ logs',flush=True)
            status['status']='PARTIAL_SIGNAL_IO_NOT_FULL_LVS'
            status['last_modified']=datetime.now().isoformat(timespec='seconds')
            atomic_json(out/'io_progress.json',status)
        remaining=[name for name in IO_ORDER if name not in accepted]
        status['remaining_ports']=remaining
        status['status']='ALL_13_SIGNAL_PORTS_EXTRACTED' if not remaining else 'PARTIAL_SIGNAL_IO_NOT_FULL_LVS'
        atomic_json(out/'io_progress.json',status)
        print(f'RESULT: {len(accepted)}/13 top-level ports verified; {len(remaining)} remain.',flush=True)
        print(f'LAYOUT: {out/(RUN_TOP+".mag")}',flush=True)
        print(f'REPORT: {out/"io_progress.json"}',flush=True)
        print('NO VDD/GND power routing, and NOT complete-adder LVS.',flush=True)
        return 0 if not status['failed'] else 6
    except (OSError,ValueError,KeyError,csv.Error,json.JSONDecodeError) as e:
        print(f'ERROR: {e}',file=sys.stderr)
        return 2

EXPECTED_INTERNAL={
 'G0','G2_0','P1_0','S0','P2_and_G1_0','P3_2_and_G1_0','P1',
 'G1_0','P1_and_G0','P3_and_G2','G3_2','P3_2','G1','G3','P2','G2','P3'
}
if __name__=='__main__':sys.exit(main())
