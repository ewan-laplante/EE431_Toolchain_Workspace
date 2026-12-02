#!/usr/bin/env python3
"""Isolated SKY130 Sklansky4 XOR connectivity audit (not a router/LVS).

Copies the signal-routed checkpoint, corrects only isolated XOR power labels,
then audits all four NAND signal connections and supplies using Magic extraction.
A disconnected NAND input is a hard failure even when supplies are connected.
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

from layout_data import read_layout, read_placement, TOP
from spice_check import check, parse_spice

HERE = Path(__file__).resolve().parent
TOP_IO = 'Sklansky_4bit_IO_Routed'
RC = Path('/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc')
LIBS = ('AND', 'OR', 'XOR', 'NAND', 'NOR', 'inverter')
OTHER = ('placement_map.csv', 'Sklansky_4bit_Placed.mag', 'Sklansky_4bit_Signal_Routes.net')
INTERNAL = {'G0','G2_0','P1_0','S0','P2_and_G1_0','P3_2_and_G1_0','P1',
            'G1_0','P1_and_G0','P3_and_G2','G3_2','P3_2','G1','G3','P2','G2','P3'}
IO_INPUTS = ('A0','B0','A1','B1','A2','B2','A3','B3')
IO_OUTPUTS = ('S0','S1','S2','S3','Cout')
OUTPUT_GATE = {'S0':'S0', 'S1':'S1','S2':'S2','S3':'S3','Cout':'G3_0'}
ALL_IO = IO_INPUTS + IO_OUTPUTS
# Both anchors are in the explicitly drawn XOR top-level Metal1, rather than
# in the lower-level NAND cell's paint.  Magic file coords are 100/um.
ANCHORS = {'VDD':(1250,2750), 'GND':(1300,-1000)}
REPLACE = {
    'VDD':'rlabel space 3210 2780 3210 2780 7 VDD',
    'GND':'rlabel space 3120 -1000 3120 -1000 7 GND'
}

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def assertions(condition, desc):
    if not condition: raise ValueError(desc)

def patch_xor(src: Path, dest: Path):
    raw=src.read_text()
    labels, shapes=read_layout(src)
    edits={}
    for name,(x,y) in ANCHORS.items():
        assertions(raw.count(REPLACE[name])==1,
                   f'{name} original XOR space label not found exactly once')
        eligible=[r for r in shapes.get('metal1',()) if r[0]<x<r[2] and r[1]<y<r[3]]
        assertions(bool(eligible),f'{name} anchor ({x},{y}) lacks top-level XOR Metal1')
        new=f'rlabel metal1 {x} {y} {x} {y} 7 {name}'
        raw=raw.replace(REPLACE[name],new)
        edits[name]={'old':REPLACE[name],'new':new,'coordinate':[x,y],
                     'metal1_rectangles':[list(r) for r in eligible]}
    dest.write_text(raw)
    assertions(len(read_layout(dest)[0]['VDD'])==1,'XOR VDD label ambiguity')
    assertions(len(read_layout(dest)[0]['GND'])==1,'XOR GND label ambiguity')
    return edits

def spice_lines(path):
    lines=[]
    for raw in path.read_text(errors='replace').splitlines():
        line=raw.strip()
        if not line or line.startswith(('*',';')): continue
        if line.startswith('+'):
            if not lines: raise ValueError('Orphan SPICE continuation')
            lines[-1]+=' '+line[1:].strip()
        else: lines.append(line)
    return lines

def spice_subckts(path):
    sections={};current=None
    for line in spice_lines(path):
        parts=line.split()
        first=parts[0].lower()
        if first=='.subckt':
            current=parts[1].lower()
            ports=[]
            for tok in parts[2:]:
                if tok.lower().startswith('params:') or '=' in tok:break
                ports.append(tok.lower())
            sections[current]={'ports':ports,'body':[]}
        elif first=='.ends':current=None
        elif current: sections[current]['body'].append(parts)
    return sections

def audit_xor_power(spice):
    sections=spice_subckts(spice)
    result={'passed':False,'subckt_ports':sections.get('xor',{}).get('ports'),
            'nand_power_nodes':[],'issues':[]}
    xor=sections.get('xor');nand=sections.get('nand')
    if not xor or not nand:
        result['issues'].append('Missing XOR or NAND extracted .subckt');return result
    for name in ('vdd','gnd'):
        if name not in xor['ports']:
            result['issues'].append(f'XOR lacks extracted {name.upper()} port')
        if name not in nand['ports']:
            result['issues'].append(f'NAND lacks extracted {name.upper()} port')
    if result['issues']:return result
    for parts in xor['body']:
        if not parts[0].lower().startswith('x') or parts[-1].lower()!='nand':continue
        nets=parts[1:-1]
        if len(nets)<len(nand['ports']):
            result['issues'].append(f'Malformed NAND call: {parts[0]}');continue
        vals=dict(zip(nand['ports'],[n.lower() for n in nets]))
        result['nand_power_nodes'].append({'instance':parts[0],
                                            'VDD':vals['vdd'],'GND':vals['gnd']})
    if len(result['nand_power_nodes'])!=4:
        result['issues'].append(f'Expected four NAND calls, found {len(result["nand_power_nodes"])}')
    vdds={r['VDD'] for r in result['nand_power_nodes']}
    gnds={r['GND'] for r in result['nand_power_nodes']}
    if vdds!={'vdd'}:result['issues'].append(f'Not all NAND supplies attached to XOR VDD: {sorted(vdds)}')
    if gnds!={'gnd'}:result['issues'].append(f'Not all NAND grounds attached to XOR GND: {sorted(gnds)}')
    if vdds & gnds: result['issues'].append('XOR VDD and GND appear electrically shorted')
    result['passed']=not result['issues']
    return result

def audit_xor_logic(spice):
    """Compare NAND gate terminal-node topology to canonical four-NAND XOR.

    Canonical equations:
      t = NAND(A, B); u = NAND(A, t); v = NAND(t, B); Y = NAND(u, v)
    No input may be left on a unique, unconnected internal node.
    """
    sections=spice_subckts(spice)
    report={'passed':False,'issues':[], 'nand_signal_nodes':{},'xor_ports':[]}
    xor=sections.get('xor');nand=sections.get('nand')
    if not xor or not nand:
        report['issues'].append('Missing XOR or NAND subcircuit')
        return report
    report['xor_ports']=xor['ports']
    required={'a','b','y'}
    if not required <= set(xor['ports']):
        report['issues'].append('XOR is missing A, B, or Y')
        return report
    nand_ports=nand['ports']
    if not required <= set(nand_ports):
        report['issues'].append('NAND is missing A, B, or Y')
        return report
    instances={}
    for entry in xor['body']:
        if not entry[0].lower().startswith('x') or entry[-1].lower() != 'nand':
            continue
        ident=entry[0][1:].lower()
        if len(entry)-2 < len(nand_ports):
            report['issues'].append(f'Malformed NAND instance {ident}')
            continue
        instances[ident]=dict(zip(nand_ports,[v.lower() for v in entry[1:-1]]))
    names=['nand_0','nand_1','nand_2','nand_3']
    if set(instances)!=set(names):
        report['issues'].append(f'Expected {names}, found {sorted(instances)}')
        return report
    report['nand_signal_nodes']={name:{p:instances[name][p] for p in ('a','b','y')} for name in names}
    t=instances['nand_0']['y']
    u=instances['nand_1']['y']
    v=instances['nand_2']['y']
    actual={
        'NAND_0/A':instances['nand_0']['a'],
        'NAND_0/B':instances['nand_0']['b'],
        'NAND_1/A':instances['nand_1']['a'],
        'NAND_1/B':instances['nand_1']['b'],
        'NAND_2/A':instances['nand_2']['a'],
        'NAND_2/B':instances['nand_2']['b'],
        'NAND_3/A':instances['nand_3']['a'],
        'NAND_3/B':instances['nand_3']['b'],
        'NAND_3/Y':instances['nand_3']['y'],
    }
    expected={
        'NAND_0/A':'a','NAND_0/B':'b','NAND_1/A':'a',
        'NAND_1/B':t,'NAND_2/A':t,'NAND_2/B':'b',
        'NAND_3/A':u,'NAND_3/B':v,'NAND_3/Y':'y',
    }
    report['canonical_equations']=['t=NAND(A,B)','u=NAND(A,t)','v=NAND(t,B)','Y=NAND(u,v)']
    for pin,expect in expected.items():
        if actual[pin] != expect:
            report['issues'].append(f'{pin}: extracted {actual[pin]!r}; expected {expect!r}')
    primary={'a','b','y'}
    if len({t,u,v}|primary)!=6:
        report['issues'].append('Intermediate XOR nodes are unexpectedly shorted to each other or an I/O port')
    # Also check no NAND input/output is unexpectedly on a supply node.
    supplies={instances[name][p] for name in names for p in ('vdd','gnd') if p in instances[name]}
    signal_nodes=set(actual.values())
    shorted=signal_nodes & supplies
    if shorted:
        report['issues'].append(f'XOR signal shorted to supply: {sorted(shorted)}')
    report['passed']=not report['issues']
    return report

def verify_signal_io(spice,work):
    with (work/'placement_map.csv').open(newline='') as fh: rows=list(csv.DictReader(fh))
    assertions(len(rows)==22,'Invalid placement CSV')
    report=check(spice,rows,sorted(INTERNAL|set(IO_INPUTS)))
    nodes,missing=parse_spice(spice,{r['magic_instance'].lower() for r in rows})
    issues=[]
    if not report['passed']:
        issues.append({'gate_signals':{k:report[k][:3] for k in
                      ('missing','shorts','opens','power_shorts')}})
    if missing:issues.append({'instances':missing})
    sections=spice_subckts(spice)
    top=sections.get(TOP_IO.lower(),{}).get('ports',[])
    if len(top)!=13 or set(top)!={p.lower() for p in ALL_IO}:
        issues.append({'top_ports':top})
    for port in ALL_IO:
        terminal=(OUTPUT_GATE[port].lower(),'y') if port in IO_OUTPUTS else None
        if terminal:
            observed=nodes.get(terminal)
            if observed!=port.lower():issues.append({'output':port,'net':observed})
    for port in IO_INPUTS:
        for row in rows:
            for pin,column in [('a','input_a'),('b','input_b')]:
                if row[column].lower()==port.lower():
                    observed=nodes.get((row['magic_instance'].lower(),pin))
                    if observed!=port.lower():issues.append({'input':port,'instance':row['magic_instance'],
                                                              'pin':pin,'net':observed})
    return {'passed':not issues,'issues':issues,'signal_connectivity':report['passed'],
            'top_level_ports':top}

def magic_audit(folder,spice_name,magic_bin,rc,timeout):
    script='\n'.join((f'load {TOP_IO}','select top cell','expand','drc style drc(full)',
                      'drc catchup','puts "PREFLIGHT_DRC: [drc list count total]"',
                      'extract all','ext2spice lvs',f'ext2spice -o {spice_name}',
                      'puts "PREFLIGHT_EXTRACTED"','quit -noprompt',''))
    log=folder/'magic_audit.log'
    try:
        result=subprocess.run([str(magic_bin),'-dnull','-noconsole','-rcfile',str(rc)],
                              cwd=folder,input=script,stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT,text=True,timeout=timeout,check=False)
        log.write_text(result.stdout)
    except subprocess.TimeoutExpired as exc:
        log.write_text(f'Magic timed out after {timeout}s\n')
        return {'passed':False,'error':'Magic timed out','log':str(log)}
    output=log.read_text(errors='replace')
    found=re.findall(r'PREFLIGHT_DRC:\s*(\d+)',output)
    sp=folder/spice_name
    return {'passed':result.returncode==0 and len(found)>0 and int(found[-1])==0
                     and 'PREFLIGHT_EXTRACTED' in output and sp.is_file(),
            'exit_code':result.returncode,'drc':int(found[-1]) if found else None,
            'spice':str(sp) if sp.is_file() else None,'log':str(log)}

def new_run(base):
    base.mkdir(parents=True,exist_ok=True)
    now=datetime.now().strftime('%Y%m%d_%H%M%S')
    for n in range(100):
        path=base/f'preflight_{now}{"_"+str(n) if n else ""}'
        if not path.exists():path.mkdir();return path
    raise ValueError('Could not allocate a new output folder')

def main():
    ap=argparse.ArgumentParser(description='Non-destructive Magic XOR power-port preflight')
    ap.add_argument('--seed-run',type=Path,required=True,
                    help='Completed Sklansky4IORouter runs/io_* path, containing Sklansky_4bit_IO_Routed.mag')
    ap.add_argument('--output',type=Path,default=HERE/'runs')
    ap.add_argument('--magicrc',type=Path,default=RC)
    ap.add_argument('--timeout',type=int,default=180)
    ap.add_argument('--prepare-only',action='store_true',help='Create isolated copies without invoking Magic')
    args=ap.parse_args()
    try:
        seed=args.seed_run.resolve()
        assertions(seed.is_dir(),f'Seed run not found: {seed}')
        prog=json.loads((seed/'io_progress.json').read_text())
        assertions(prog.get('status')=='ALL_13_SIGNAL_PORTS_EXTRACTED',
                   'Seed must have status ALL_13_SIGNAL_PORTS_EXTRACTED')
        assertions(set(prog.get('accepted_ports',()))==set(ALL_IO),'All 13 ports must be accepted')
        assertions(prog.get('internal_signal_nets_verified')==17,'Need 17 previously verified nets')
        names=[f'{name}.mag' for name in LIBS]+list(OTHER)+[TOP_IO+'.mag']
        for name in names:
            assertions((seed/name).is_file(),f'Missing seed input: {name}')
        for name in list(LIBS)+[TOP]:
            file=f'{name}.mag'
            assertions(sha(seed/file)==sha(HERE/'input'/file),
                       f'Unexpected modified library/placement file: {file}')
        for name in ('placement_map.csv','Sklansky_4bit_Signal_Routes.net'):
            assertions(sha(seed/name)==sha(HERE/'input'/name),f'Unexpected source file: {name}')
        assertions(read_placement(seed/(TOP_IO+'.mag'))==read_placement(seed/(TOP+'.mag')),
                   'Seed gate placements differ from original 22-cell placement')
        work=new_run(args.output.resolve())
        original=work/'original';corrected=work/'corrected'
        for folder in [original,corrected]:
            folder.mkdir()
            for name in names:shutil.copy2(seed/name,folder/name)
        edits=patch_xor(original/'XOR.mag',corrected/'XOR.mag')
        assertions(sha(original/(TOP_IO+'.mag'))==sha(corrected/(TOP_IO+'.mag')),
                   'Top-level routing was modified unexpectedly')
        status={'status':'PREPARED','created':datetime.now().isoformat(timespec='seconds'),
                'seed':str(seed),'seed_sha256':sha(seed/(TOP_IO+'.mag')),
                'original':str(original),'corrected':str(corrected),'xor_label_edits':edits,
                'power_routed':False,'full_lvs_passed':False,
                'note':'No supply rails added. Port-label repair is experimental until fresh Magic extraction passes.'}
        (work/'power_report.json').write_text(json.dumps(status,indent=2)+'\n')
        print(f'RUN: {work}\nSEED: 22 gates; all 17 internal nets and all 13 I/O ports previously accepted.',flush=True)
        print('COPY: original and corrected layouts are separate; seed is unchanged.',flush=True)
        print('XOR: both power labels relocated onto existing top-level Metal1 in corrected copy.',flush=True)
        if args.prepare_only:
            print('PREPARED ONLY: Magic not invoked.');return 0
        exe=shutil.which('magic');rc=args.magicrc.resolve()
        assertions(exe and rc.is_file(),'Magic executable or sky130A.magicrc not found')
        for stage,folder in [('original',original),('corrected',corrected)]:
            print(f'AUDITING {stage}...',flush=True)
            result=magic_audit(folder,f'{stage}.spice',exe,rc,args.timeout)
            status[stage+'_audit']=result
            if not result['passed']:
                status['status']=stage.upper()+'_MAGIC_FAILED'
                (work/'power_report.json').write_text(json.dumps(status,indent=2)+'\n')
                print(f'FAIL: {stage} DRC/extraction. See {folder/"magic_audit.log"}',flush=True)
                return 4
            sp=folder/f'{stage}.spice'
            power=audit_xor_power(sp)
            logic=audit_xor_logic(sp)
            signals=verify_signal_io(sp,folder)
            status[stage+'_power']=power
            status[stage+'_xor_logic']=logic
            status[stage+'_signals']=signals
            print(f'  Magic DRC={result["drc"]}; XOR supply pins={power["subckt_ports"]}; NAND XOR logic={logic["passed"]}; signal I/O={signals["passed"]}',flush=True)
            if not signals['passed']:
                status['status']=stage.upper()+'_SIGNALS_CHANGED'
                (work/'power_report.json').write_text(json.dumps(status,indent=2)+'\n')
                print(f'FAIL: {stage} signal connectivity changed; see JSON.',flush=True)
                return 5
        passed=status['corrected_power']['passed'] and status['corrected_xor_logic']['passed']
        status['status']='XOR_POWER_AND_LOGIC_VERIFIED' if passed else 'XOR_REPAIR_REQUIRED'
        (work/'power_report.json').write_text(json.dumps(status,indent=2)+'\n')
        if not passed:
            if status['corrected_power']['issues']:
                print('POWER ISSUES:',status['corrected_power']['issues'],flush=True)
            if status['corrected_xor_logic']['issues']:
                print('LOGIC ISSUES:',status['corrected_xor_logic']['issues'],flush=True)
            print('STOP: Do not power-route until XOR supply AND NAND logic connectivity both pass.',flush=True)
            print(f'REPORT: {work/"power_report.json"}',flush=True)
            return 6
        print('PASS: XOR power and all four NAND logic connections verified.',flush=True)
        print('PASS: DRC=0 and 17 signal nets + 13 ports preserved in corrected isolated copy.',flush=True)
        print('POWER ROUTING REMAINS: other cells, all global VDD/GND rails, top-level supply ports, full LVS.',flush=True)
        print(f'REPORT: {work/"power_report.json"}',flush=True)
        return 0
    except (OSError,ValueError,KeyError,TypeError,csv.Error,json.JSONDecodeError) as err:
        print(f'ERROR: {err}',file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
