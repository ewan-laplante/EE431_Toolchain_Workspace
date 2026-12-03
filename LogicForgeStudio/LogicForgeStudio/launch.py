#!/usr/bin/env python3
"""LogicForge Studio: launch the modern local browser GUI or invoke the CLI."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from logicforge.circuit import parse_cv, infer_buses, CircuitError
from logicforge.builder import build_project
from logicforge.ai_cv import generate_ai, ir_to_cv
from logicforge.server import serve
from logicforge.jobs import start as start_job, status as job_status
from logicforge.workflows import (verify_cv, verify_existing, add_testbench,
                                  analyze_existing, compare_variants, package_existing, prove_existing_schematic, verify_waveform_csv)


def main():
    p=argparse.ArgumentParser(prog='logicforge',description='Local-first, general-purpose CircuitVerse to Xschem workspace builder')
    sub=p.add_subparsers(dest='cmd')
    srv=sub.add_parser('serve',help='Start the modern browser-based GUI (default)')
    srv.add_argument('--port',type=int,default=8765)
    srv.add_argument('--no-browser',action='store_true')
    inspect=sub.add_parser('inspect',help='Inspect the CircuitVerse input/output pins and gates')
    inspect.add_argument('--cv',required=True)
    build=sub.add_parser('build',help='Convert and verify a project using a configured reference')
    build.add_argument('--cv',required=True)
    build.add_argument('--cells',action='append',default=[],help='Optional directory searched recursively for .sch/.sym; repeatable (not needed for standard-only builds)')
    build.add_argument('--out',required=True,help='Root directory where the project will be created')
    build.add_argument('--name',help='Optional project name')
    build.add_argument('--preset',default='adder',help='Reference preset (use with --reference preset)')
    build.add_argument('--config',help='Complete JSON configuration file (reference expressions, widths, mappings, etc.)')
    build.add_argument('--reference',help='Reference type for no-config builds: preset or netlist (default: netlist, not independent)')
    build.add_argument('--overwrite',action='store_true')
    build.add_argument('--no-zip',action='store_true')
    verify_cv_parser=sub.add_parser('verify-cv',help='Check a .cv against a reference without generating a workspace')
    verify_cv_parser.add_argument('--cv',required=True)
    verify_cv_parser.add_argument('--config',help='JSON config containing reference settings')
    verify_cv_parser.add_argument('--mode',choices=['quick','full'],default='quick')
    verify_cv_parser.add_argument('--report',help='Optional output JSON path')
    run=sub.add_parser('run-stage',help='Run one simulation stage for an existing generated workspace')
    run.add_argument('--workspace',required=True)
    run.add_argument('--mode',default='quick');run.add_argument('--stage',choices=['all','netlist','simulate','verify'],required=True)
    direct=sub.add_parser('verify-waveform',help='Compare existing ngspice wrdata to expected CSV; no workspace required')
    direct.add_argument('--waveform',required=True);direct.add_argument('--vectors',required=True)
    direct.add_argument('--period-ns',type=float,default=100);direct.add_argument('--vdd',type=float,default=1.8)
    direct.add_argument('--sample-fraction',type=float,default=.65)
    verify_ex=sub.add_parser('verify-existing',help='Check a finished Xschem workspace and optionally saved waveforms')
    verify_ex.add_argument('--workspace',required=True)
    verify_ex.add_argument('--mode',help='Existing testbench mode, if available')
    verify_ex.add_argument('--waveform',help='Existing ngspice wrdata .dat')
    verify_ex.add_argument('--vectors',help='Independent expected vectors CSV for a hand-built project')
    verify_ex.add_argument('--period-ns',type=float)
    verify_ex.add_argument('--vdd',type=float)
    verify_ex.add_argument('--write-report',action='store_true')
    add_tb=sub.add_parser('add-testbench',help='Add a testbench to an existing Xschem schematic without rebuilding it')
    add_tb.add_argument('--workspace',required=True);add_tb.add_argument('--cv',required=True)
    add_tb.add_argument('--module',help='Existing module stem in sch/')
    add_tb.add_argument('--config');add_tb.add_argument('--mode',choices=['quick','full'],default='quick')
    add_tb.add_argument('--overwrite',action='store_true')
    formal=sub.add_parser('formal-existing',help='Recheck saved Xschem wire labels against the original CV (generated gate schematics only)')
    formal.add_argument('--workspace',required=True);formal.add_argument('--cv')
    analyze=sub.add_parser('analyze-existing',help='Read current saved load and timing reports without rebuilding')
    analyze.add_argument('--workspace',required=True)
    comparison=sub.add_parser('compare',help='Compare process/cell/buffer configurations with separate pre-layout estimates')
    comparison.add_argument('--cv',required=True);comparison.add_argument('--cells',action='append',default=[])
    comparison.add_argument('--out',required=True);comparison.add_argument('--config',required=True)
    comparison.add_argument('--variants',required=True,help='JSON array of {name,overrides}')
    bundle=sub.add_parser('package-existing',help='Package an already-edited workspace without converting again')
    bundle.add_argument('--workspace',required=True);bundle.add_argument('--out')
    bundle.add_argument('--include-waveforms',action='store_true')
    ai=sub.add_parser('ai',help='Experimental natural-language to CircuitVerse (requires OpenAI API key)')
    ai.add_argument('--prompt',required=True)
    ai.add_argument('--model',default='gpt-6.2-sol')
    ai.add_argument('--out',required=True,help='Output .cv path')
    ir=sub.add_parser('ir',help='Convert validated gate-level JSON to a CircuitVerse .cv locally (no API)')
    ir.add_argument('--json',required=True)
    ir.add_argument('--out',required=True)
    args=p.parse_args()
    try:
        if args.cmd in (None,'serve'):
            serve(port=getattr(args,'port',8765),browser=not getattr(args,'no_browser',False));return
        if args.cmd=='inspect':
            c=parse_cv(args.cv)
            print(json.dumps({'name':c.name,'inputs':c.input_pins,'outputs':c.output_pins,
                              'input_buses':infer_buses(c.input_pins),'output_buses':infer_buses(c.output_pins),
                              'gates':len(c.gates),'max_depth':max((g.depth for g in c.gates),default=0)},indent=2));return
        if args.cmd=='build':
            config=json.loads(Path(args.config).read_text()) if args.config else {
                'project_name':args.name,
                'reference':{'type':args.reference or 'netlist','name':args.preset}}
            if args.name:config['project_name']=args.name
            print(json.dumps(build_project(args.cv,args.cells,args.out,config,args.overwrite,not args.no_zip),indent=2));return
        if args.cmd=='verify-cv':
            cfg=json.loads(Path(args.config).read_text()) if args.config else {}
            print(json.dumps(verify_cv(args.cv,cfg,args.mode,args.report),indent=2));return
        if args.cmd=='run-stage':
            import time
            job=start_job(args.workspace,args.mode,args.stage)
            print('Started',args.stage,'job in',job['workspace'])
            while True:
                new=job_status(job['job_id'])
                if new['status']!='RUNNING':
                    print(new['log_tail']);print('Stage:',new['status']);return 0 if new['status']=='PASS' else 1
                time.sleep(.5)
        if args.cmd=='verify-waveform':
            result=verify_waveform_csv(args.vectors,args.waveform,period_ns=args.period_ns,vdd=args.vdd,sample_fraction=args.sample_fraction)
            print(json.dumps(result,indent=2));return 1 if result['status']=='FAIL' else 0
        if args.cmd=='verify-existing':
            data=verify_existing(args.workspace,args.mode,args.waveform,args.vectors,args.period_ns,args.vdd,write_report=args.write_report)
            print(json.dumps(data,indent=2));return 1 if data['status']=='FAIL' else 0
        if args.cmd=='add-testbench':
            cfg=json.loads(Path(args.config).read_text()) if args.config else {}
            print(json.dumps(add_testbench(args.workspace,args.cv,cfg,args.mode,args.module,args.overwrite),indent=2));return
        if args.cmd=='formal-existing':
            result=prove_existing_schematic(args.workspace,args.cv)
            print(json.dumps(result,indent=2));return 1 if result['status']=='FAIL' else 0
        if args.cmd=='analyze-existing':
            print(json.dumps(analyze_existing(args.workspace),indent=2));return
        if args.cmd=='compare':
            cfg=json.loads(Path(args.config).read_text())
            print(json.dumps(compare_variants(args.cv,args.cells,args.out,cfg,json.loads(Path(args.variants).read_text())),indent=2));return
        if args.cmd=='package-existing':
            print(json.dumps(package_existing(args.workspace,args.out,args.include_waveforms),indent=2));return
        if args.cmd=='ai':
            print(json.dumps(generate_ai(args.prompt,args.model,None,Path(args.out)),indent=2));return
        if args.cmd=='ir':
            print(json.dumps(ir_to_cv(json.loads(Path(args.json).read_text()),Path(args.out)),indent=2));return
    except (CircuitError,ValueError,OSError) as e:
        print('ERROR:',e,file=sys.stderr)
        return 1
    return 0

if __name__=='__main__':raise SystemExit(main())
