#!/usr/bin/env python3
"""Reproduce complete 8-bit Sklansky physical layout from a verified lower4 .mag.

One command: Xschem reference -> preserve lower4 + place upper4 -> route 28
new nets + 14 upper I/O + 64 upper power -> fresh DRC/extraction -> Netgen.
Each run is isolated. A mismatch is a FAILURE, never reported as success.
"""
from __future__ import annotations
import argparse,datetime,hashlib,json,os,re,shutil,subprocess,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PLACE=ROOT/'placer'/'place_extension.py'
ROUTE=ROOT/'router'/'route_8bit.py'
MRC=Path('/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc')
NSET=Path('/usr/local/share/pdk/sky130A/libs.tech/netgen/sky130A_setup.tcl')
TOP='Sklansky_8bit_Combined'
REF_TOP='Sklansky_8bit_custom_SKY130'
CELLS=('AND','OR','XOR','NAND','NOR','inverter')
EXT_INPUTS=tuple(x for i in range(8) for x in ('A'+str(i),'B'+str(i)))
EXT_OUTPUTS=tuple('S'+str(i) for i in range(8))+('G7_0','P7_0')
REF_PORTS=set(x.lower() for x in EXT_INPUTS+EXT_OUTPUTS+('VDD','GND'))

def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def unique_run(base):
    base.mkdir(parents=True,exist_ok=True)
    stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    for i in range(999):
        p=base/(f'eight_{stamp}' if not i else f'eight_{stamp}_{i:02d}')
        if not p.exists():return p
    raise ValueError('Cannot allocate new run directory')
def output_json(path,obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')

def parse_spice_subckts(spice):
    # Keep the Xschem circuit descriptions and SPICE device primitives, not
    # testbench stimulus, .lib corner libraries or simulation control cards.
    defs=[];inside=False;lines=[];name=None
    for line in spice.read_text(errors='replace').splitlines():
        trimmed=line.strip()
        if re.match(r'^\.subckt\s+',trimmed,re.I):
            require(not inside,'Nested subcircuit in Xschem SPICE')
            name=trimmed.split()[1];inside=True;lines=[line]
        elif inside:
            lines.append(line)
            if re.match(r'^\.ends(?:\s|$)',trimmed,re.I):
                defs.append((name,lines));inside=False;lines=[]
    require(not inside,'Unterminated .subckt in Xschem reference')
    found={n.lower():lst for n,lst in defs}
    require(len(found)==len(defs),'Duplicated .subckt definition')
    for mandatory in (REF_TOP,'Sklansky_4bit_custom_SKY130','Sklansky_8bit_extension_custom_SKY130',
                      'AND','OR','XOR','NAND','NOR','Inverter'):
        require(mandatory.lower() in found,'Xschem reference missing .subckt '+mandatory)
    top_lines=found[REF_TOP.lower()]
    merged_header=top_lines[0].strip()
    for ln in top_lines[1:]:
        if ln.strip().startswith('+'):
            merged_header+=' '+ln.strip()[1:].strip()
        else:
            break
    header=merged_header.split()
    ports=[v.lower() for v in header[2:] if '=' not in v and not v.lower().startswith('params:')]
    require(len(ports)==28 and set(ports)==REF_PORTS,
            f'Original full 8-bit Xschem must have 28 ports (16 input+10 output+2 supply), found {ports}')
    return defs

def create_reference(work,run,explicit=None):
    refdir=run/'reference';refdir.mkdir(exist_ok=True)
    if explicit is not None:
        source=explicit.resolve();require(source.is_file(),'Reference SPICE missing: '+str(source))
    else:
        schem=work/'sch'/'Sklansky_8bit_tb_full.sch'
        require(schem.is_file(),'Need full Xschem testbench '+str(schem)+' or --reference path/to/8bit.spice')
        exe=shutil.which('xschem');require(exe,'xschem missing from PATH, supply --reference from a fresh full-8-bit simulation')
        source=refdir/'Sklansky_8bit_tb_full.spice'
        # Use the exact successful netlisting flags from this project's original
        # scripts/run_simulation.sh, but without running a lengthy ngspice test.
        cmd=[exe,'-n','-s','-x','-q','-o',str(refdir),'sch/Sklansky_8bit_tb_full.sch']
        with (refdir/'xschem.log').open('w') as f:
            proc=subprocess.run(cmd,cwd=work,stdout=f,stderr=subprocess.STDOUT,text=True,timeout=300)
        require(proc.returncode==0 and source.is_file(),
                'Fresh 8-bit Xschem testbench netlist failed; see '+str(refdir/'xschem.log'))
    defs=parse_spice_subckts(source)
    dest=refdir/'Sklansky8_full_Xschem_LVS.spice'
    text='* Unmodified original Xschem transistor-level subcircuit definitions\n'
    text+='* This is NOT an interface-aligned or CSV-synthesized substitute\n\n'
    for n,lines in defs:text+='\n'.join(lines)+'\n\n'
    text+='.end\n';dest.write_text(text)
    output_json(refdir/'reference_origin.json',{'source':str(source),'sha256':sha(source),
                                            'subcircuits':[n for n,_ in defs],
                                            'full_8bit_reference_ports':sorted(REF_PORTS),'lvs_spice':str(dest)})
    print('REFERENCE: generated from actual 8-bit Xschem (28 original ports)',flush=True)
    return dest

def workspace_of(here,explicit):
    if explicit:return explicit.resolve()
    for x in [Path.cwd(),*Path.cwd().parents,HERE,*HERE.parents]:
        if (x/'magic'/'cells').is_dir() and (x/'sch').is_dir():return x.resolve()
    raise ValueError('Cannot detect 8-bit workspace; use --workspace /path/to/workspace')

def preflight(work,light=False):
    from_path=str(ROOT/'placer')
    if from_path not in sys.path:sys.path.insert(0,from_path)
    import place_extension as pl
    rows=pl.read_csvs();mapping=pl.validate_schematics(rows)
    require(len(mapping)==32,'Upper 8-bit schematic mapping incomplete')
    pairs=[('upper_8bit_extension.sch','Sklansky_8bit_extension_custom_SKY130.sch'),
           ('full_8bit.sch','Sklansky_8bit_custom_SKY130.sch'),
           ('upper_gate_connections.csv','circuitverse_gate_connections.csv')]
    for included,current in pairs:
        actual=work/('docs' if current.endswith('.csv') else 'sch')/current
        require(actual.is_file(),f'Missing workspace source {actual}')
        bundled=ROOT/'placer'/'reference'/included
        require(sha(bundled)==sha(actual),
                f'Source file changed since the verified mapping was built: {actual}. Do not route until the two sources are reconciled.')
    cells=work/'magic'/'cells'
    lower=work/'magic'/'blocks'/'lower4'
    for master in CELLS:
        a=cells/(master+'.mag');b=lower/(master+'.mag')
        require(a.is_file() and b.is_file(),f'Missing {master}.mag in {cells} or {lower}')
        require(sha(a)==sha(b),f'{master}.mag differs between active 8-bit library and copied 4-bit gate library')
    require(sha(cells/'XOR.mag')=='87f14387af3b87c3f6e626f86af68193c0177132e0034442c7f97cb9df30b152',
            'XOR.mag must be the repaired 4-bit LVS-verified XOR master')
    source=lower/'Sklansky_4bit_Power_Routed.mag'
    require(source.is_file(),'Copy the LVS-verified routed 4-bit Magic layout to magic/blocks/lower4 first')
    placed=pl.placement_records(source)
    require(len(placed)==22,'Lower4 .mag must contain exactly 22 placed gates')
    pl.adjust_lower_ports(source.read_text())  # no changes, validates exact port layout
    router_dir=str(ROOT/'router')
    if router_dir not in sys.path:sys.path.insert(0,router_dir)
    from layout_data import read_layout
    from shared import top_ports
    labels,_=read_layout(source)
    physical=top_ports(source)
    old_ports={x for i in range(4) for x in ('A'+str(i),'B'+str(i))}|{f'S{i}' for i in range(4)}|{'Cout','VDD','GND'}
    require(set(physical)==old_ports,'Copied lower4 has unexpected top-level ports: '+repr(sorted(physical)))
    for power,coordinate in (('VDD',(98000,91000)),('GND',(-25000,93500))):
        matches=[lab for lab in labels.get(power,[]) if lab.layer=='metal4']
        require(physical.get(power)=='metal4' and len(matches)==1,
                f'Lower4 {power} must have exactly one exported Metal4 port')
        lab=matches[0]
        center=((lab.x1+lab.x2)//2,(lab.y1+lab.y2)//2)
        require(max(abs(center[0]-coordinate[0]),abs(center[1]-coordinate[1]))<=200,
                f'Existing lower4 {power} power port not at expected bus location {coordinate}: {center}')
    if not light:
        require(shutil.which('magic'),'Missing magic executable (Docker?)')
        require(shutil.which('netgen'),'Missing netgen executable (Docker?)')
        require(MRC.is_file() and NSET.is_file(),'Missing Magic or Netgen SKY130A configuration')
    print('PREFLIGHT PASS: 22 verified-source lower instances; 32 extension Xschem/CSV gates; correct XOR',flush=True)
    return {'workspace':str(work),'lower4_sha256':sha(source),
            'upper_schematic_sha256':sha(work/'sch'/'Sklansky_8bit_extension_custom_SKY130.sch'),
            'full_schematic_sha256':sha(work/'sch'/'Sklansky_8bit_custom_SKY130.sch')}

def run_stage(command,cwd,logfile):
    print('RUNNING:', ' '.join(str(a) for a in command),flush=True)
    # Stream useful progress while storing full logs for audit.
    with logfile.open('w') as log:
        proc=subprocess.Popen([str(c) for c in command],cwd=cwd,stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT,bufsize=1,text=True)
        for line in proc.stdout:
            print(line,end='',flush=True)
            log.write(line)
        returncode=proc.wait()
    require(returncode==0,f'Stage failed (exit {returncode}). See {logfile}. No LVS PASS claimed.')

def final_verify(work,run,reference):
    final=run/'final_lvs';final.mkdir(exist_ok=True)
    for cell in CELLS:shutil.copy2(run/(cell+'.mag'),final/(cell+'.mag'))
    shutil.copy2(run/(TOP+'.mag'),final/(TOP+'.mag'))
    magic=shutil.which('magic');netgen=shutil.which('netgen')
    tcl='\n'.join((f'load {TOP}','select top cell','expand','drc style drc(full)','box values -500um -200um 4200um 1300um','drc check','drc catchup',
                   'set d [drc list count total]','puts "INDEPENDENT_FINAL_DRC: $d"',
                   'if {$d == 0} {extract all;ext2spice lvs;',
                   'ext2spice -o Sklansky8_layout_lvs.spice;',
                   'puts "INDEPENDENT_EXTRACTION_COMPLETE"}',
                   'quit -noprompt',''))
    with (final/'magic_final.log').open('w') as f:
        p=subprocess.run([magic,'-dnull','-noconsole','-rcfile',str(MRC)],input=tcl,cwd=final,
                          stdout=f,stderr=subprocess.STDOUT,text=True,timeout=300)
    contents=(final/'magic_final.log').read_text()
    require(p.returncode==0 and re.search(r'INDEPENDENT_FINAL_DRC:\s*0\b',contents)
            and 'INDEPENDENT_EXTRACTION_COMPLETE' in contents,
            'Independent full-adder Magic DRC/extraction failed: '+str(final/'magic_final.log'))
    spice=final/'Sklansky8_layout_lvs.spice'
    require(spice.is_file() and spice.stat().st_size>100,'No layout SPICE produced')
    cmd=[netgen,'-batch','lvs',str(spice)+' '+TOP,
         str(reference)+' '+REF_TOP,str(NSET),'lvs_report.txt']
    with (final/'netgen.log').open('w') as log:
        p=subprocess.run(cmd,cwd=final,stdout=log,stderr=subprocess.STDOUT,text=True,timeout=300)
    report=final/'lvs_report.txt';require(report.is_file(),'Netgen did not produce an LVS report')
    result=re.findall(r'Final result:\s*(.+)',report.read_text(),re.I)
    verdict=result[-1].strip() if result else '<missing final verdict>'
    require(p.returncode==0 and verdict.lower()=='circuits match uniquely.',
            f'Full 8-bit LVS did not match: {verdict}. Read {report} and {final/"netgen.log"}')
    print('INDEPENDENT_FINAL_DRC: 0',flush=True)
    print('FINAL NETGEN: '+verdict,flush=True)
    return {'status':'PASS_DRC_0_FULL_8BIT_XSCHEM_LVS','lvs_verdict':verdict,
            'layout':str(final/(TOP+'.mag')),'layout_spice':str(spice),'reference':str(reference),
            'lvs_report':str(report)}

def main(argv=None):
    p=argparse.ArgumentParser(description='Complete 8-bit place/route/DRC/LVS: reuse routed 4-bit physical block')
    p.add_argument('--workspace',type=Path)
    p.add_argument('--preflight',action='store_true')
    p.add_argument('--resume',type=Path,help='Resume an 8-bit run stopped on a rejected route')
    p.add_argument('--reference',type=Path,help='Fresh Xschem-generated full 8-bit SPICE with all block subcircuits')
    p.add_argument('--max-signal-attempts',type=int,default=70)
    p.add_argument('--max-io-attempts',type=int,default=90)
    p.add_argument('--max-power-attempts',type=int,default=21)
    args=p.parse_args(argv)
    try:
        work=workspace_of(HERE,args.workspace)
        if args.preflight:
            preflight(work,light=True)
            print('No placement, routing, DRC or LVS was run (--preflight).',flush=True)
            return 0
        provenance=preflight(work)
        if args.resume:
            run=args.resume.resolve()
            require(run.is_dir() and (run/'placement_manifest.json').is_file(),'Invalid --resume run')
            source=(run/'reference'/'Sklansky8_full_Xschem_LVS.spice')
            require(source.is_file(),'Existing run missing reference')
            require(json.loads((run/'project_provenance.json').read_text())==provenance,
                    'Workspace sources have changed since this run; do not resume')
        else:
            run=unique_run(work/'magic'/'verification'/'runs')
            run.mkdir()
            output_json(run/'project_provenance.json',provenance)
            source=create_reference(work,run,args.reference)
            run_stage([sys.executable,PLACE,'--workspace',work,'--output',run],work,run/'placer_console.log')
        route_cmd=[sys.executable,ROUTE,'--run',run,
                   '--max-signal-attempts',args.max_signal_attempts,
                   '--max-io-attempts',args.max_io_attempts,
                   '--max-power-attempts',args.max_power_attempts]
        run_stage(route_cmd,work,run/'router_console.log')
        result=final_verify(work,run,source)
        result['project_provenance']=provenance
        output_json(run/'reproduction_report.json',result)
        print('SUCCESS: ',result['status'],flush=True)
        print('Layout: ',result['layout'],flush=True)
        print('LVS: ',result['lvs_report'],flush=True)
        return 0
    except (ValueError,KeyError,OSError,subprocess.TimeoutExpired) as e:
        print('PIPELINE STOPPED:',str(e),file=sys.stderr)
        print('No DRC/LVS pass is claimed for this run. Original lower4 source remains unchanged.',file=sys.stderr)
        return 2
if __name__=='__main__':raise SystemExit(main())
