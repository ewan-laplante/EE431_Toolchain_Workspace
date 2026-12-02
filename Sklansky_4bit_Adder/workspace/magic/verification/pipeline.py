#!/usr/bin/env python3
"""Portable, fail-closed, end-to-end Sklansky4 Magic reproducibility test.

Requires ONLY sibling cells/, placer/, router/, verification/ and a reference
SPICE file imported into verification/reference/. All generated outputs live
inside verification/runs/. No files under the original magic/automation tree
are ever read, modified, or needed.
"""
from __future__ import annotations
import argparse
from collections import OrderedDict
import csv
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
MAGIC_RC='/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc'
TOP='Sklansky_4bit_Power_Routed'
CELLS=('AND','NAND','NOR','OR','XOR','inverter')
EXPECTED={
    'AND':'65a1d22c852aa62e9554d238f1a1d8bbe4983b126d2d561952c8415dd9e75f60',
    'NAND':'83c03af4fdf6ac7b546ca8e57ae8dcef77cb4dc988c47e9c7c2f9b1ca8b3474a',
    'NOR':'dbe0a00df078a9493e21adaaff4d6a08343e5c2d0c2a21f6b06482858f4e607b',
    'OR':'9ed410d279edf59f5e0b7fabac00e993bce5bd59bb91d7591fce18f81cf346ad',
    'XOR':'87f14387af3b87c3f6e626f86af68193c0177132e0034442c7f97cb9df30b152',
    'inverter':'053bf132591b18ad023605fd7a0a051e78a8f8654966fdd5bbb3a4bb3dc6c7d8',
}


def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def require(condition,message):
    if not condition:raise RuntimeError(message)


def preflight(check_tools):
    for name in ('placer','router','verification','cells'):
        require((ROOT/name).is_dir(),f'Missing clean workspace component {ROOT/name}')
    for name,expected in EXPECTED.items():
        f=ROOT/'cells'/f'{name}.mag'
        require(f.is_file(),f'Missing gate master {f}')
        actual=digest(f)
        require(actual==expected,
            f'{name}.mag differs from the EXACT verified cell!\n'
            f'Current {actual}\nVerified {expected}\n'
            f'Use the bundled corrected cells or inspect modifications before running.')
    for f in ('4bit_sklansky.cv','Sklansky_4bit_custom_SKY130.sch','gate_connections.csv'):
        require((ROOT/'placer/reference'/f).is_file(),f'Missing placer source: {f}')
    ref=HERE/'reference/Sklansky4_reference_aligned.spice'
    require(ref.is_file(),
        'Missing LVS reference. Run: python3 verification/prepare_reference.py '
        '/path/to/simulation_results/Sklansky_4bit_tb.spice')
    text=ref.read_text()
    found=re.findall(r'(?im)^\.subckt\s+Sklansky_4bit_custom_SKY130\s+([^\n]+)',text)
    require(len(found)==1,'Aligned reference has no unique top-level adder')
    ports=found[0].split()
    expect='A0 B0 A1 B1 A2 B2 A3 B3 S0 S1 S2 S3 Cout VDD GND'.split()
    require([p.lower() for p in ports]==[p.lower() for p in expect],f'Reference interface mismatch: {ports}')
    if check_tools:
        for name in ('magic','netgen'):
            require(shutil.which(name) is not None,f'{name} executable not on PATH')
        require(Path(MAGIC_RC).is_file(),f'Missing Magic rcfile: {MAGIC_RC}')
        require(Path('/usr/local/share/pdk/sky130A/libs.tech/netgen/sky130A_setup.tcl').is_file(),
                'Missing SKY130 Netgen setup.tcl')
    return {'master_sha256':{n:digest(ROOT/'cells'/f'{n}.mag') for n in CELLS},
            'reference_sha256':digest(ref)}


def run_cmd(cmd, log, cwd=None, timeout=None):
    print('COMMAND:', ' '.join(map(str,cmd)),flush=True)
    log.parent.mkdir(parents=True,exist_ok=True)
    with log.open('w') as fh:
        try:
            result=subprocess.run(cmd,cwd=cwd,stdout=fh,stderr=subprocess.STDOUT,
                text=True,check=False,timeout=timeout)
        except subprocess.TimeoutExpired as e:
            raise RuntimeError(f'Command timed out; inspect {log}') from e
    require(result.returncode==0,f'Command failed exit={result.returncode}; inspect {log}\n'
            + '\n'.join(log.read_text(errors='replace').splitlines()[-14:]))
    return log.read_text(errors='replace')


def run_magic(work,cmds,log):
    process=subprocess.run(['magic','-dnull','-noconsole','-rcfile',MAGIC_RC],
         input='\n'.join(cmds)+'\n',cwd=work,stdout=subprocess.PIPE,
         stderr=subprocess.STDOUT,text=True,check=False,timeout=300)
    log.write_text(process.stdout)
    require(process.returncode==0, f'Magic failed; inspect {log}')
    return process.stdout


def make_netfile(mapping,destination):
    with mapping.open(newline='') as fh: rows=list(csv.DictReader(fh))
    require(len(rows)==22,'Placement map does not have 22 gates')
    nets=OrderedDict()
    for row in rows:
        for pin,field in (('Y','logic_output'),('A','input_a'),('B','input_b')):
            net=row[field]
            require(net and row['magic_instance'],'Incomplete placement map')
            nets.setdefault(net,[]).append(f"{row['magic_instance']}/{pin}")
    groups=[vs for vs in nets.values() if len(vs)>1]
    require(len(groups)==25,f'Expected 25 multi-terminal nets, found {len(groups)}')
    destination.write_text(' Netlist File\n\n'+'\n\n'.join('\n'.join(pins) for pins in groups)+'\n\n')
    return rows


def stage_code(stage,run):
    target=run/'stages'/stage
    target.mkdir(parents=True)
    for source in (ROOT/'router'/stage).glob('*.py'):
        shutil.copy2(source,target/source.name)
    # Stage execution happens in isolated copies, not in magic/router/.
    # Keep the shared contact recipe alongside each copied router.
    shutil.copy2(ROOT/'router/contact_recipe.py',target/'contact_recipe.py')
    (target/'input').mkdir()
    return target


def copy_placer_inputs(placed,target):
    for item in ('placement_map.csv','Sklansky_4bit_Placed.mag','Sklansky_4bit_Signal_Routes.net'):
        shutil.copy2(placed/item,target/item)
    for n in CELLS:shutil.copy2(placed/f'{n}.mag',target/f'{n}.mag')


def latest(folder,glob):
    choices=sorted(p for p in folder.glob(glob) if p.is_dir())
    require(len(choices)==1,f'Expected one output {glob}, found {len(choices)} under {folder}')
    return choices[0]


def audit_xor(run):
    temp=run/'xor_master_audit'
    temp.mkdir()
    for n in CELLS:shutil.copy2(ROOT/'cells'/f'{n}.mag',temp/f'{n}.mag')
    log=temp/'magic.log'
    output=run_magic(temp,[
        'load XOR','select top cell','expand','drc style drc(full)',
        'box values -500um -200um 1400um 1100um','drc check','drc catchup',
        'puts "MASTER_DRC: [drc list count total]"',
        'extract all','ext2spice lvs','ext2spice -o master_xor.spice',
        'puts "MASTER_EXTRACTED"','quit -noprompt'],log)
    require(re.search(r'MASTER_DRC:\s*0\b',output) is not None,'XOR master DRC check failed')
    require('MASTER_EXTRACTED' in output,'XOR master extraction incomplete')
    sys.path.insert(0,str(ROOT/'router/xor_checks'))
    from power_preflight import audit_xor_power,audit_xor_logic
    power=audit_xor_power(temp/'master_xor.spice')
    logic=audit_xor_logic(temp/'master_xor.spice')
    (temp/'report.json').write_text(json.dumps({'power':power,'logic':logic},indent=2)+'\n')
    require(power['passed'] and logic['passed'],f'XOR repaired-master electrical checks failed: {temp/"report.json"}')
    print('PASS: repaired XOR master has clean DRC, all four NAND paths and both power pins',flush=True)


def prepare_accepted(io,run,power_stage):
    # The source cells ALREADY contain the user's repaired, uniquely verified XOR.
    # No potentially destructive XOR fix is repeated. The power router expects
    # the older repair tool's accepted-directory/report contract; reproduce
    # that contract here only AFTER the independent master audit above.
    target=run/'repaired_master_verified'
    accepted=target/'accepted'
    accepted.mkdir(parents=True)
    for f in [f'{n}.mag' for n in CELLS]+[
        'Sklansky_4bit_Placed.mag','placement_map.csv',
        'Sklansky_4bit_Signal_Routes.net','Sklansky_4bit_IO_Routed.mag']:
        shutil.copy2(io/f,accepted/f)
    source=accepted/'Sklansky_4bit_IO_Routed.mag'
    final=accepted/'Sklansky_4bit_IO_Routed_XOR_Repaired.mag'
    shutil.copy2(source,final)
    report={'status':'XOR_MASTER_REPAIRED_DRC_AND_EXTRACTION_VERIFIED',
        'selected_candidate':'already_repaired_and_freshly_audited',
        'accepted_layout':str(final.resolve()),
        'note':'Already-repaired master separately DRC/extraction audited; only created compatible handoff.'}
    (target/'repair_report.json').write_text(json.dumps(report,indent=2)+'\n')
    shutil.copy2(accepted/'XOR.mag',power_stage/'input/XOR.mag')
    return target


def verify_final(run,power_output):
    work=run/'final_lvs'
    work.mkdir()
    for n in CELLS:shutil.copy2(power_output/f'{n}.mag',work/f'{n}.mag')
    shutil.copy2(power_output/f'{TOP}.mag',work/f'{TOP}.mag')
    require(len(re.findall(r'(?m)^use\s+', (work/f'{TOP}.mag').read_text()))==22,
            'Saved final layout does not contain exactly 22 instances')
    log=work/'magic_final.log'
    output=run_magic(work,[
       f'load {TOP}','select top cell','expand',
       'drc style drc(full)',
       'box values -500um -200um 1400um 1100um','drc check','drc catchup',
       'puts "INDEPENDENT_FINAL_DRC: [drc list count total]"',
       'extract all','ext2spice lvs','ext2spice -o Sklansky4_layout_lvs.spice',
       'puts "FINAL_SPICE_EXTRACTED"','quit -noprompt'],log)
    require(re.search(r'INDEPENDENT_FINAL_DRC:\s*0\b',output) is not None,
            'Independent DRC failed; inspect '+str(log))
    require('FINAL_SPICE_EXTRACTED' in output and (work/'Sklansky4_layout_lvs.spice').is_file(),
            'Final SPICE extraction failed')
    ref=HERE/'reference/Sklansky4_reference_aligned.spice'
    shutil.copy2(ref,work/'Sklansky4_reference_aligned.spice')
    setup='/usr/local/share/pdk/sky130A/libs.tech/netgen/sky130A_setup.tcl'
    cmd=['netgen','-batch','lvs',
         f'Sklansky4_layout_lvs.spice {TOP}',
         'Sklansky4_reference_aligned.spice Sklansky_4bit_custom_SKY130',
         setup,'lvs_report.txt']
    output=run_cmd(cmd,work/'netgen.log',cwd=work,timeout=600)
    report=(work/'lvs_report.txt')
    require(report.is_file(),'Netgen did not create lvs_report.txt')
    contents=report.read_text(errors='replace')
    require('Final result: Circuits match uniquely.' in contents,
            'LVS DID NOT PASS; inspect '+str(report))
    require('Top level cell failed pin matching' not in contents,
            'LVS pin matching failed; inspect '+str(report))
    print('PASS: final Magic DRC 0 and Netgen LVS uniquely matched',flush=True)
    return work


def pipeline(args):
    software=preflight(check_tools=not args.preflight)
    if args.preflight:
        print('STATIC PREFLIGHT PASS: all 6 exact verified gate cells, bundled placer data, reference SPICE')
        print('Full Magic/LVS run NOT attempted in --preflight mode.')
        return 0
    base=HERE/'runs'
    base.mkdir(exist_ok=True)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
    run=None
    for index in range(100):
        candidate=base/(f'clean_{stamp}'+(f'_{index}' if index else ''))
        if not candidate.exists(): candidate.mkdir();run=candidate;break
    require(run is not None,'Could not create unique run directory')
    status={'status':'RUNNING','created':datetime.now().isoformat(timespec='seconds'),
            'input_sha256':software,'stages':{}}
    def write(): (run/'reproduction_report.json').write_text(json.dumps(status,indent=2,sort_keys=True)+'\n')
    write()
    print('FRESH REPRODUCTION RUN:',run,flush=True)
    try:
        scratch=run/'scratch_workspace'
        (scratch/'sch').mkdir(parents=True)
        (scratch/'magic/cells').mkdir(parents=True)
        shutil.copy2(ROOT/'placer/reference/Sklansky_4bit_custom_SKY130.sch',
                     scratch/'sch/Sklansky_4bit_custom_SKY130.sch')
        for n in CELLS:shutil.copy2(ROOT/'cells'/f'{n}.mag',scratch/'magic/cells'/f'{n}.mag')
        placed=run/'placement'
        run_cmd([sys.executable,str(ROOT/'placer/place_4bit.py'),
                 '--workspace',str(scratch),'--cv',str(ROOT/'placer/reference/4bit_sklansky.cv'),
                 '--connections',str(ROOT/'placer/reference/gate_connections.csv'),
                 '--output-dir',str(placed)],run/'placer.log',timeout=300)
        require((placed/'Sklansky_4bit_Placed.mag').exists(),'Placement output missing')
        make_netfile(placed/'placement_map.csv',placed/'Sklansky_4bit_Signal_Routes.net')
        status['stages']['placement']='PASS';write();print('PASS: 22 gates placed',flush=True)
        internal=stage_code('internal',run)
        copy_placer_inputs(placed,internal/'input')
        run_cmd([sys.executable,str(internal/'route_batch.py'),'--execute',
                 '--input',str(internal/'input'),'--output',str(internal/'runs'),
                 '--max-nets','17','--max-candidates',str(args.max_candidates)],
                run/'internal.log',timeout=args.stage_timeout)
        irun=latest(internal/'runs','batch_*')
        ip=json.loads((irun/'progress.json').read_text())
        require(ip.get('status')=='ALL_17_INTERNAL_SIGNAL_NETS_VERIFIED',
                'Internal routing did not complete all 17 nets; inspect '+str(run/'internal.log'))
        status['stages']['internal']='PASS';write();print('PASS: all 17 internal nets',flush=True)
        io=stage_code('io',run)
        copy_placer_inputs(placed,io/'input')
        run_cmd([sys.executable,str(io/'route_io.py'),'--seed-run',str(irun),
                 '--execute','--output',str(io/'runs'),'--max-ports','13',
                 '--max-candidates',str(args.max_candidates)],
                run/'io.log',timeout=args.stage_timeout)
        iorun=latest(io/'runs','io_*')
        ios=json.loads((iorun/'io_progress.json').read_text())
        require(ios.get('status')=='ALL_13_SIGNAL_PORTS_EXTRACTED',
                'I/O router did not complete all ports; inspect '+str(run/'io.log'))
        status['stages']['io']='PASS';write();print('PASS: all 13 signal ports',flush=True)
        audit_xor(run)
        status['stages']['repaired_xor']='PASS';write()
        power=stage_code('power',run)
        copy_placer_inputs(placed,power/'input')
        repair=prepare_accepted(iorun,run,power)
        run_cmd([sys.executable,str(power/'route_power.py'),'--repair-run',str(repair),
                 '--execute','--output',str(power/'runs'),'--max-connections','44',
                 '--max-candidates',str(args.max_candidates)],
                run/'power.log',timeout=args.stage_timeout)
        prun=latest(power/'runs','power_*')
        ps=json.loads((prun/'power_progress.json').read_text())
        require(ps.get('status') in ('ALL_44_POWER_TAPS_VERIFIED', 'ALL_44_POWER_CONNECTIONS_VERIFIED')
                or len(ps.get('accepted_connections',[]))==44 and not ps.get('remaining_connections'),
                'Power router did not complete all 44 taps; inspect '+str(run/'power.log'))
        status['stages']['power']='PASS';write();print('PASS: all 44 gate supply connections',flush=True)
        final=verify_final(run,prun)
        status['stages']['drc_and_lvs']='PASS'
        status['status']='PASS_DRC_0_LVS_ALIGNED_REFERENCE'
        status['final_layout']=str(final/f'{TOP}.mag')
        status['lvs_report']=str(final/'lvs_report.txt')
        write()
        print('REPRODUCTION VERIFIED:',status['status'],flush=True)
        print('Report:',run/'reproduction_report.json',flush=True)
        return 0
    except Exception as exc:
        status['status']='FAILED';status['failure']=str(exc);write()
        print('FAILED (original cells untouched):',exc,file=sys.stderr,flush=True)
        print('Full logs:',run,file=sys.stderr,flush=True)
        return 2


def main():
    parser=argparse.ArgumentParser(description='Sklansky4 clean-room placement, routing, DRC and LVS')
    parser.add_argument('--preflight',action='store_true',help='Static source/hash/reference check only, no Magic')
    parser.add_argument('--max-candidates',type=int,default=64)
    parser.add_argument('--stage-timeout',type=int,default=7200)
    args=parser.parse_args()
    try:return pipeline(args)
    except Exception as exc:print('PREFLIGHT FAILED:',exc,file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
