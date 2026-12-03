#!/usr/bin/env python3
"""Experimental 16-bit P&R pipeline: verified 8-bit seed -> 75 new gates ->
DRC/extracted incremental router -> independent Magic DRC -> Netgen LVS.
It fails closed on any invalid geometry, missing files, or nonmatching schematic.
"""
from __future__ import annotations
import argparse,datetime,hashlib,json,re,shutil,subprocess,sys
from pathlib import Path
from place_16bit import read_rows,match_schematic,sha,WORK,LOWER,RC,TOP,need

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
NETGEN_RC=Path('/usr/local/share/pdk/sky130A/libs.tech/netgen/sky130A_setup.tcl')
REF_TOP='Sklansky_16bit_custom_SKY130'
MPR=HERE/'router'/'route_16bit.py'
CELLS=('AND','OR','XOR','NAND','NOR','inverter')
EXT_IN={f'{p}{i}' for i in range(16) for p in ('A','B')}
EXT_OUT={f'S{i}' for i in range(16)}|{'Cout'}
REF_PORTS={p.lower() for p in EXT_IN|EXT_OUT|{'VDD','GND'}}

def parse_subcircuits(path):
    lines=[];defs=[];active=False
    for raw in path.read_text(errors='replace').splitlines():
        s=raw.strip()
        if re.match(r'^\.subckt\s+',s,re.I):
            need(not active,'Nested SPICE subcircuit')
            active=True;lines=[raw]
        elif active:
            lines.append(raw)
            if re.match(r'^\.ends(?:\s|$)',s,re.I):
                defs.append(lines);active=False;lines=[]
    need(not active and bool(defs),'Missing or unterminated subcircuits')
    seen={}
    for block in defs:
        key=block[0].split()[1].lower()
        need(key not in seen,'Duplicate .subckt '+key)
        seen[key]=block
    for key in (REF_TOP,'Sklansky_8bit_custom_SKY130',
                'Sklansky_16bit_extension_custom_SKY130',
                'Sklansky_4bit_custom_SKY130','Sklansky_8bit_extension_custom_SKY130',
                *CELLS):
        need(key.lower() in seen,'Missing Xschem circuit '+key)
    lines=seen[REF_TOP.lower()]
    header=lines[0].strip()
    for line in lines[1:]:
        if line.strip().startswith('+'):header+=' '+line.strip()[1:].strip()
        else:break
    pins=[x.lower() for x in header.split()[2:] if '=' not in x and not x.lower().startswith('params:')]
    need(len(pins)==51 and set(pins)==REF_PORTS,
         'Full 16-bit reference must have 51 exact ports; got '+str(pins))
    return defs

def reference_from_xschem(run,reference=None):
    refdir=run/'reference';refdir.mkdir(exist_ok=True)
    if reference is not None:
        inp=reference.resolve();need(inp.is_file(),'Reference netlist missing '+str(inp))
    else:
        xschem=shutil.which('xschem');need(xschem is not None,'Missing xschem executable')
        inp=refdir/'Sklansky_16bit_tb_quick.spice'
        cmd=[xschem,'-n','-s','-x','-q','-o',str(refdir),'sch/Sklansky_16bit_tb_quick.sch']
        with (refdir/'xschem.log').open('w') as log:
            p=subprocess.run(cmd,cwd=WORK,stdout=log,stderr=subprocess.STDOUT,text=True,timeout=400)
        need(p.returncode==0 and inp.is_file(),
             'Xschem failed; inspect '+str(refdir/'xschem.log'))
    circuits=parse_subcircuits(inp)
    dest=refdir/'Sklansky16_original_Xschem_LVS.spice'
    dest.write_text('* Fresh Xschem transistor-level definitions, NOT a synthetic CSV-based netlist\n\n'+
                    '\n\n'.join('\n'.join(block) for block in circuits)+'\n\n.end\n')
    (refdir/'reference_origin.json').write_text(json.dumps({'source':str(inp),'sha256':sha(inp)},indent=2)+'\n')
    return dest

def checked_run(cmd,cwd,logfile):
    print('COMMAND:', ' '.join(map(str,cmd)),flush=True)
    with logfile.open('w') as f:
        proc=subprocess.Popen(list(map(str,cmd)),cwd=cwd,stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT,text=True,bufsize=1)
        for line in proc.stdout:
            print(line,end='',flush=True);f.write(line)
        returncode=proc.wait()
    need(returncode==0,'Stage failed (exit '+str(returncode)+'): '+str(logfile))

def preflight(require_tools=False):
    import_manifest=LOWER/'import_manifest.json'
    need(import_manifest.is_file(),'Run import_verified_8bit.py first')
    provenance=json.loads(import_manifest.read_text())
    need(provenance['status']=='IMPORTED_DRC_0_LVS_MATCH','Lower8 macro has no verification provenance')
    need(sha(LOWER/'Sklansky_8bit_Combined.mag')==provenance['lower_layout_sha256'],
         'Lower8 macro has changed since import')
    for cell in CELLS:
        need(sha(LOWER/(cell+'.mag'))==provenance['masters_sha256'][cell]
             and sha(WORK/'magic'/'cells'/(cell+'.mag'))==provenance['masters_sha256'][cell],
             'Unverified gate master '+cell)
    lower,upper=read_rows();match_schematic(upper)
    need((WORK/'sch'/'Sklansky_16bit_custom_SKY130.sch').is_file(),'Missing 16-bit Xschem')
    if require_tools:
        for exe in ('magic','netgen','xschem'):
            need(shutil.which(exe) is not None,'Missing tool '+exe)
        need(RC.is_file() and NETGEN_RC.is_file(),'Missing sky130A technology rc')
    print('PREFLIGHT PASS: 54 source LVS gates + 75 mapped extension gates; 16-bit schema',flush=True)
    return provenance

def verify(run,reference):
    sys.path.insert(0,str(MPR.parent))
    from shared import (EXT_IN as EXTENSION_INPUTS, EXT_OUT as EXTENSION_OUTPUTS,
                        cells_and_nets, electrical, metal_supply_connections)
    from spice_check import logical_pins, parse_spice

    final=run/'final_lvs';final.mkdir(exist_ok=True)
    for name in (TOP+'.mag',*(cell+'.mag' for cell in CELLS)):
        shutil.copy2(run/name,final/name)
    tcl='\n'.join((f'load {TOP}','select top cell','expand','drc style drc(full)',
                   'box values -500um -200um 8200um 2900um','drc check','drc catchup',
                   'set d [drc list count total]','puts "INDEPENDENT_FINAL_DRC: $d"',
                   'if {$d == 0} {extract all;ext2spice lvs;',
                   'ext2spice -o Sklansky16_layout_lvs.spice;',
                   'puts "INDEPENDENT_EXTRACTION_COMPLETE"}',
                   'quit -noprompt',''))
    with (final/'magic_final.log').open('w') as f:
        p=subprocess.run(['magic','-dnull','-noconsole','-rcfile',str(RC)],
                         cwd=final,input=tcl,stdout=f,stderr=subprocess.STDOUT,text=True,timeout=600)
    output=(final/'magic_final.log').read_text()
    need(p.returncode==0 and re.search(r'INDEPENDENT_FINAL_DRC:\s*0\b',output)
         and 'INDEPENDENT_EXTRACTION_COMPLETE' in output,
         'Independent full DRC or extraction failed; see '+str(final/'magic_final.log'))
    spice=final/'Sklansky16_layout_lvs.spice'
    need(spice.is_file() and spice.stat().st_size>100,'Magic did not write extracted SPICE')
    rows,_,_,_,lower,remaining=cells_and_nets(run)
    signal_ports=EXT_IN|EXT_OUT
    power={(row['magic_instance'],rail) for row in rows for rail in ('VDD','GND')}
    connectivity=electrical(final,spice,rows,lower|remaining|signal_ports,
                            signal_ports|{'VDD','GND'},power)
    need(connectivity['passed'],'Independent extracted connectivity failed: '+repr(connectivity['issues']))
    wired=metal_supply_connections(final/(TOP+'.ext'),rows)
    missing_power={f'{inst}/{rail}' for inst,rail in power}-wired
    need(not missing_power,'Independent physical supply check found opens: '+repr(sorted(missing_power)))
    pins=logical_pins(rows)
    physical,missing=parse_spice(spice,{inst for inst,_ in pins})
    named_ports={port.lower() for port in signal_ports}
    named_pins={pin:net for pin,net in pins.items() if net in named_ports}
    wrong_pins={pin:(net,physical.get(pin)) for pin,net in named_pins.items()
                if physical.get(pin)!=net}
    need(not missing and not wrong_pins,'Independent named port checks failed: '+repr(wrong_pins))
    connectivity_log=final/'connectivity.json'
    connectivity_log.write_text(json.dumps({'gates':len(rows), 'new_internal_routes':len(remaining),
        'extension_io_routes':len(EXTENSION_INPUTS)+len(EXTENSION_OUTPUTS),
        'physical_supply_straps':len(wired),
        'extension_supply_straps':sum(row['origin']=='upper8' for row in rows)*2,
        'named_signal_port_bindings':len(named_pins), 'status':'PASS'},indent=2)+'\n')
    cmd=['netgen','-batch','lvs',str(spice)+' '+TOP,
         str(reference)+' '+REF_TOP,str(NETGEN_RC),'lvs_report.txt']
    with (final/'netgen.log').open('w') as f:
        p=subprocess.run(cmd,cwd=final,stdout=f,stderr=subprocess.STDOUT,text=True,timeout=600)
    report=final/'lvs_report.txt';need(report.is_file(),'Netgen did not write LVS report')
    results=re.findall(r'Final result:\s*(.+)',report.read_text(),re.I)
    verdict=results[-1].strip() if results else '<missing verdict>'
    need(p.returncode==0 and verdict.lower()=='circuits match uniquely.',
         '16-bit schematic did not LVS match: '+verdict+'; see '+str(report))
    print('INDEPENDENT_FINAL_DRC: 0')
    print('FINAL NETGEN:',verdict)
    print('SUCCESS: PASS_DRC_0_FULL_16BIT_XSCHEM_LVS')
    return {'status':'PASS_DRC_0_FULL_16BIT_XSCHEM_LVS',
            'layout':str(final/(TOP+'.mag')),'lvs_report':str(report),
            'connectivity_report':str(connectivity_log)}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--preflight',action='store_true')
    ap.add_argument('--resume',type=Path)
    ap.add_argument('--reference',type=Path,help='Existing fresh Xschem-generated 16-bit SPICE')
    ap.add_argument('--max-signal-attempts',type=int,default=90)
    ap.add_argument('--max-io-attempts',type=int,default=90)
    ap.add_argument('--max-power-attempts',type=int,default=65)
    ap.add_argument('--auto-recover',action='store_true')
    ap.add_argument('--max-recoveries',type=int,default=6)
    ap.add_argument('--rewind-depth',type=int,default=18)
    args=ap.parse_args()
    provenance=preflight(require_tools=not args.preflight)
    if args.preflight:
        print('No placement/routing/DRC/LVS attempted (--preflight).')
        return
    if args.resume:
        run=args.resume.resolve();need(run.is_dir() and (run/'placement_manifest.json').is_file(),'Invalid resume run')
        reference=run/'reference'/'Sklansky16_original_Xschem_LVS.spice'
        need(reference.is_file(),'Run missing saved 16-bit Xschem reference')
    else:
        base=WORK/'magic'/'verification'/'runs';base.mkdir(parents=True,exist_ok=True)
        name='sixteen_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        run=base/name;need(not run.exists(),'Output run already exists')
        # New reference is generated independently BEFORE placement.
        run.mkdir()
        reference=reference_from_xschem(run,args.reference)
        checked_run([sys.executable,HERE/'place_16bit.py','--output',run/'placement'],
                    WORK,run/'placer_console.log')
        # The router operates on an immutable copy of the DRC-clean placement.
        placement=run/'placement'
        for item in placement.iterdir():
            if item.is_file():shutil.copy2(item,run/item.name)
    cmd=[sys.executable,MPR,'--run',run,'--power-maze','--auto-recover','--conflict-recover',
         '--max-recoveries',args.max_recoveries,'--rewind-depth',args.rewind_depth,
         '--max-signal-attempts',args.max_signal_attempts,
         '--max-io-attempts',args.max_io_attempts,
         '--max-power-attempts',args.max_power_attempts]
    checked_run(cmd,WORK,run/'router_console.log')
    report=verify(run,reference)
    report['lower8']=provenance
    (run/'reproduction_report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('LAYOUT:',report['layout'])
    print('LVS REPORT:',report['lvs_report'])

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,subprocess.TimeoutExpired) as ex:
        print('PIPELINE STOPPED:',ex,file=sys.stderr)
        print('NO 16-BIT DRC/LVS PASS CLAIMED.',file=sys.stderr)
        raise SystemExit(2)
