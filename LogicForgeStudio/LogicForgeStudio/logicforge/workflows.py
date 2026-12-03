"""Independent steps and verification of already-existing workspaces.

No external executables or uploaded scripts are executed by these helpers.
Only the explicit ngspice simulation command in a generated workspace runs tools.
"""
from __future__ import annotations
import bisect, csv, copy, datetime, json, re, shutil, tempfile, zipfile
from pathlib import Path
from .circuit import CircuitError, parse_cv, choose_buses
from .reference import Reference, generate_vectors
from .builder import (build_project, testbench, ROOT, slug)
from .processes import resolved_process
from . import xschem_primitives as legacy


def _workspace(path):
    p=Path(path).expanduser().resolve()
    if (p/'workspace').is_dir():p=p/'workspace'
    if not p.is_dir():raise CircuitError(f'Workspace directory not found: {p}')
    return p


def _read_json(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def _ports(sym):
    return legacy.extract_pins(sym)


def inspect_existing(workspace):
    """Read *current* symbol paths on disk. Does not repeat a stored proof."""
    root=_workspace(workspace)
    sch=root/'sch';dev=root/'devices';docs=root/'docs'
    if not sch.is_dir():raise CircuitError(f'Missing sch/ directory: {sch}')
    files=list(sch.glob('*.sch'))
    if not files:raise CircuitError('No .sch files found in sch/')
    errors=[];warnings=[];instances=0
    external=('sky130_fd_pr/','gf180mcu_fd_pr/','ihp-sg13g2/','devices/','sky130_fd_sc_','gf180mcu_fd_sc_')
    for f in files:
        for name in re.findall(r'^C \{([^}]+\.sym)\}',f.read_text(errors='replace'),re.M):
            instances+=1
            if name.startswith('devices/'):
                if not (dev/Path(name).name).exists():warnings.append(f'{f.name}: external Xschem device symbol {name} (library must resolve it)')
            elif name.startswith(external):
                warnings.append(f'{f.name}: external PDK symbol {name} (not checked locally)')
            elif not (sch/Path(name).name).exists():
                errors.append(f'{f.name}: missing local symbol {name}')
    modes=_read_json(docs/'sim_modes.json',{})
    if not isinstance(modes,dict):errors.append('docs/sim_modes.json must contain an object');modes={}
    for mode,meta in modes.items():
        if not (sch/(meta['testbench']+'.sch')).exists():errors.append(f'{mode}: testbench schematic missing')
        if not (docs/meta['vector_file']).exists():errors.append(f'{mode}: expected-vector CSV missing')
    proof=_read_json(docs/'formal_equivalence.json')
    return {'status':'FAIL' if errors else 'PASS','workspace':str(root),'schematics':len(files),'symbol_instances':instances,
            'errors':errors,'warnings':warnings[:40],'modes':list(modes),
            'recorded_proof':{'status':proof.get('status'),'note':'Stored build-time result only; this is NOT a new equivalence proof after hand edits.'} if proof else None,
            'note':'Structural file/path check only. SPICE behavior and electrical correctness need simulator results.'}


def verify_waveform_csv(csv_path, waveform_path, *, period_ns=100., vdd=1.8, sample_fraction=.65, column_names=None):
    """Verify an existing ngspice wrdata file against independently prepared vectors.

    Vector CSV column order (excluding optional 'case') must match wrdata signals
    following the first time column; custom column_names can override.
    """
    vector_file=Path(csv_path).expanduser().resolve();waveform=Path(waveform_path).expanduser().resolve()
    if not vector_file.is_file():raise CircuitError('Expected vectors CSV not found: '+str(vector_file))
    if not waveform.is_file():raise CircuitError('Waveform file not found: '+str(waveform))
    period_ns=float(period_ns);vdd=float(vdd);sample_fraction=float(sample_fraction)
    if not 0<sample_fraction<1 or not 0<period_ns<=1e9 or not 0<vdd<=20:
        raise CircuitError('Require 0 < sampling fraction < 1, positive vector period and VDD')
    with vector_file.open(newline='') as f:
        rows=list(csv.DictReader(f))
    if not rows:raise CircuitError('Expected-vector CSV is empty')
    pins=[k for k in rows[0] if k!='case']
    if not pins:raise CircuitError('CSV has no signal columns')
    if len(pins)!=len(set(pins)):raise CircuitError('Duplicate signal columns in CSV')
    names=column_names or pins
    if set(names)!=set(pins) or len(names)!=len(pins):raise CircuitError('Waveform signal order must include exactly the CSV pins')
    for i,row in enumerate(rows):
        for name in pins:
            if row[name] not in ('0','1'):raise CircuitError(f'CSV row {i+1} {name}: expected 0 or 1')
    # Stream and retain only the two samples needed around each vector's sample time.
    samples=[(i+sample_fraction)*period_ns*1e-9 for i in range(len(rows))]
    target=0;before=None;last_time=None
    mismatch=[];tested=0;unstable=[];data_points=0
    with waveform.open(errors='replace') as f:
        for raw in f:
            if target>=len(samples):break
            try:values=[float(t.replace('D','e').replace('d','e')) for t in raw.split()]
            except ValueError:continue  # ngspice wrdata may have a heading
            if len(values)!=len(names)+1:continue
            when=values[0]
            if not all(abs(x)<1e300 for x in values):raise CircuitError('Waveform includes invalid numeric sample')
            if last_time is not None and when<=last_time:raise CircuitError('Waveform times not strictly increasing')
            last_time=when;data_points+=1
            if before is not None:
                while target<len(samples) and before[0]<=samples[target]<=when:
                    weight=(samples[target]-before[0])/(when-before[0])
                    measured={n:before[j+1]+weight*(values[j+1]-before[j+1]) for j,n in enumerate(names)}
                    middle=[n for n,value in measured.items() if .25*vdd<value<.75*vdd]
                    wrong={name:{'expected':int(rows[target][name]),'observed':int(measured[name]>=vdd/2)}
                           for name in pins if int(measured[name]>=vdd/2)!=int(rows[target][name])}
                    if middle and len(unstable)<8:unstable.append({'vector':target,'pins':middle})
                    if wrong and len(mismatch)<8:mismatch.append({'vector':target,'signals':wrong})
                    tested+=1;target+=1
            before=values
    if tested<len(rows):raise CircuitError(f'Waveform too short: checked {tested} / {len(rows)} expected vectors')
    status='FAIL' if mismatch or unstable else 'PASS'
    return {'status':status,'vectors_checked':tested,'waveform_samples_read':data_points,
            'mismatches':mismatch,'unstable':unstable,'waveform':str(waveform),'vector_file':str(vector_file),
            'note':'Measured digital voltages compared to supplied CSV. Independence depends on how expected CSV was produced.'}


def verify_existing(workspace,mode=None,waveform=None,vector_csv=None,period_ns=None,vdd=None,sample_fraction=.65,write_report=False):
    root=_workspace(workspace);structure=inspect_existing(root)
    result={'status':structure['status'],'structure':structure,'waveform_result':None}
    if waveform or vector_csv or mode:
        if vector_csv:
            if not waveform:raise CircuitError('Supply a waveform path when verifying your own expected CSV')
            checked=verify_waveform_csv(vector_csv,waveform,period_ns=period_ns or 100,vdd=vdd or 1.8,
                                        sample_fraction=sample_fraction)
        else:
            meta=_read_json(root/'docs/sim_modes.json',{})
            if not meta:raise CircuitError('No saved simulation metadata. Provide expected CSV and waveform for a manually assembled design.')
            if mode is None:mode=next(iter(meta))
            if mode not in meta:raise CircuitError('Unknown test mode '+str(mode)+'. Choices: '+', '.join(meta))
            entry=meta[mode];wave=Path(waveform) if waveform else root/'simulation_results'/entry['waveform']
            checked=verify_waveform_csv(root/'docs'/entry['vector_file'],wave,period_ns=period_ns or entry['period_ns'],
                                        vdd=vdd or entry['vdd'],sample_fraction=sample_fraction,
                                        column_names=entry['inputs']+entry['outputs'])
            audit=_read_json(root/'docs/cv_audit.json',{})
            checked['expected_data_source']='independent reference' if audit.get('independent_reference') else 'CircuitVerse netlist itself; not independent verification'
        result['waveform_result']=checked
        if checked['status']!='PASS':result['status']='FAIL'
    if write_report:
        target=root/'docs'/'independent_verification_report.json';target.parent.mkdir(exist_ok=True)
        target.write_text(json.dumps(result,indent=2)+'\n');result['report_path']=str(target)
    return result


def verify_cv(cv,config=None,mode='quick',report_to=None):
    c=parse_cv(cv);cfg=config or {};refspec=cfg.get('reference',{'type':'netlist'})
    ref=Reference(c.input_pins,c.output_pins,refspec,Path(cv).resolve().parent)
    inputs=choose_buses(c.input_pins,cfg.get('buses',{}).get('inputs'))
    outputs=choose_buses(c.output_pins,cfg.get('buses',{}).get('outputs'))
    tb=cfg.get('testbench',{})
    vectors=generate_vectors(c.input_pins,mode,int(tb.get('quick_vectors',128)),int(tb.get('full_max_input_bits',12)),ref=ref)
    expected=ref.generate(vectors,inputs,outputs,c.evaluate)
    failures=[]
    for index,(inp,correct) in enumerate(zip(vectors,expected)):
        actual=c.evaluate(inp)
        if actual!=correct and len(failures)<12:
            failures.append({'vector':index,'inputs':inp,'expected':correct,'observed':actual})
    result={'status':'FAIL' if failures else 'PASS','cases':len(vectors),'reference':ref.kind,
            'independent':ref.kind!='netlist','failures':failures,
            'note':'CV-only/netlist reference checks self-consistency, not independent functionality.' if ref.kind=='netlist' else 'Checked against the configured independent expected behavior.'}
    if report_to:
        p=Path(report_to).expanduser().resolve();p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps(result,indent=2)+'\n');result['report_path']=str(p)
    return result


def _write_vectors_csv(destination,inputs,outputs,vectors,expected):
    with Path(destination).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['case']+inputs+outputs)
        writer.writeheader()
        for idx,(iv,ov) in enumerate(zip(vectors,expected)):writer.writerow({'case':idx,**iv,**ov})


def add_testbench(workspace,cv,config=None,mode='quick',module=None,overwrite=False):
    """Build a testbench for an *existing* Xschem module without rebuilding schematic."""
    root=_workspace(workspace);cfg=config or {};c=parse_cv(cv)
    sch=root/'sch';docs=root/'docs';scripts=root/'scripts'
    for p in (sch,docs,scripts,root/'simulation_results'):p.mkdir(parents=True,exist_ok=True)
    if not module:
        candidates=[p.stem for p in sch.glob('*.sym') if p.stem.endswith('_custom')]
        if len(candidates)!=1:raise CircuitError('Provide --module: cannot uniquely identify the existing .sym file')
        module=candidates[0]
    symbol=sch/(module+'.sym');schematic=sch/(module+'.sch')
    if not symbol.is_file() or not schematic.is_file():raise CircuitError(f'Requires existing sch/{module}.sch and .sym')
    pins=_ports(symbol)
    for port in c.input_pins+c.output_pins+['VDD','GND']:
        if port not in pins:raise CircuitError(f'Existing {module}.sym missing pin {port}')
    ref=Reference(c.input_pins,c.output_pins,cfg.get('reference',{'type':'netlist'}),Path(cv).resolve().parent)
    vectors=generate_vectors(c.input_pins,mode,int(cfg.get('testbench',{}).get('quick_vectors',128)),
                             int(cfg.get('testbench',{}).get('full_max_input_bits',12)),ref=ref)
    inp=choose_buses(c.input_pins,cfg.get('buses',{}).get('inputs'));out=choose_buses(c.output_pins,cfg.get('buses',{}).get('outputs'))
    expected=ref.generate(vectors,inp,out,c.evaluate)
    # Do not silently create invalid expected values: the CV must match independent reference.
    for i,(vec,exp) in enumerate(zip(vectors,expected)):
        if c.evaluate(vec)!=exp:raise CircuitError(f'CV disagrees with reference at vector {i}; cannot generate trusted testbench')
    for name in ('TB_VSOURCE.sym','TB_SPICE_COMMANDS.sym'):
        shutil.copy2(ROOT/'assets'/name,sch/name)
    for name in ('ipin.sym','opin.sym','iopin.sym','lab_pin.sym'):
        for dest in (root/'devices',sch,sch/'devices'):
            dest.mkdir(parents=True,exist_ok=True)
            shutil.copy2(ROOT/'assets'/name,dest/name)
    current=_read_json(docs/'sim_modes.json',{})
    if mode in current and not overwrite:raise CircuitError(f'Testbench mode {mode} exists; choose overwrite')
    bench=sch/(module+'_tb_'+mode+'.sch')
    if bench.exists() and not overwrite:raise CircuitError(f'Testbench exists: {bench}')
    pdk=resolved_process(cfg)
    libnames=[p.name for p in (root/'libraries').glob('*') if p.suffix.lower() in ('.spice','.sp','.spi','.cdl','.cir')]
    info=testbench(sch,module,pins,c.input_pins,c.output_pins,vectors,mode,
                   float(cfg.get('testbench',{}).get('period_ns',100)),
                   float(cfg.get('testbench',{}).get('vdd',pdk['voltage'])),libnames)
    _write_vectors_csv(docs/info['vector_file'],c.input_pins,c.output_pins,vectors,expected)
    current[mode]=info;(docs/'sim_modes.json').write_text(json.dumps(current,indent=2)+'\n')
    audit=_read_json(docs/'cv_audit.json',{})
    audit.update({'independent_reference':ref.kind!='netlist','reference_type':ref.kind})
    (docs/'cv_audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    from .builder import WORKSPACE_VERIFY
    verifier=scripts/'verify_workspace.py'
    if not verifier.exists():verifier.write_text(WORKSPACE_VERIFY);verifier.chmod(0o755)
    original=root/'original_uploads';original.mkdir(exist_ok=True)
    saved=original/Path(cv).name
    if not saved.exists():shutil.copy2(cv,saved)
    for source,dest in [('run_generic_simulation.sh','run_simulation.sh'),('verify_generic_waveforms.py','verify_waveforms.py'),
                        ('setup_libraries.py','setup_libraries.py'),('configure_models.py','configure_models.py')]:
        target=scripts/dest
        if not target.exists():shutil.copy2(ROOT/'assets'/source,target);target.chmod(0o755)
    with (root/'README.md').open('a') as readme:
        readme.write(f'\n## Added testbench: `{mode}`\n\nRun from `workspace/`:\n\n'
            f'```bash\nbash scripts/run_simulation.sh {mode}\npython3 scripts/verify_waveforms.py simulation_results/{info["waveform"]} --mode {mode}\n```\n'
            '\nThese checks use the expected reference vectors saved in `docs/`.\n')
    return {'status':'PASS','testbench':str(bench),'vectors':len(vectors),'reference':ref.kind,'independent':ref.kind!='netlist'}


def analyze_existing(workspace):
    root=_workspace(workspace)
    docs=root/'docs';timing=_read_json(docs/'timing_analysis.json')
    load=_read_json(docs/'load_analysis.json');buffers=_read_json(docs/'buffer_report.json')
    if timing is None and load is None:raise CircuitError('No existing timing or load reports; build analysis first or use Compare to create new estimates')
    return {'status':'PASS','workspace':str(root),'timing':timing,'loading':load,'buffers':buffers,
            'note':'Reports saved at build time. Edits to cells or wires after the report was generated are NOT included.'}


def _deep_merge(base,patch):
    result=copy.deepcopy(base)
    for k,v in patch.items():
        if k in result and isinstance(result[k],dict) and isinstance(v,dict):result[k]=_deep_merge(result[k],v)
        else:result[k]=copy.deepcopy(v)
    return result


def compare_variants(cv,cell_paths,out,base_config,variants,keep_workspaces=True):
    """Run matched build/analysis profiles and write reproducible CSV+JSON comparison.

    No SPICE simulation is claimed or performed. These are Liberty prelayout estimates.
    """
    if not isinstance(variants,list) or not 2<=len(variants)<=12:
        raise CircuitError('Comparison requires 2–12 variant objects')
    out=Path(out).expanduser().resolve();out.mkdir(parents=True,exist_ok=True)
    folder=out/('Comparison_'+slug(base_config.get('project_name') or Path(cv).stem))
    if folder.exists():folder=folder.with_name(folder.name+'_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
    folder.mkdir(parents=True,exist_ok=False)
    results=[]
    for idx,variant in enumerate(variants):
        if not isinstance(variant,dict):raise CircuitError('Each variant must be a JSON object')
        label=slug(variant.get('name') or ('variant_'+str(idx+1)))
        cfg=_deep_merge(base_config,variant.get('overrides',{}))
        cfg['project_name']=f'comparison_{idx+1}_{label}'
        # Comparisons can opt out of lengthy TB emission, but not analysis.
        cfg.setdefault('steps',{})['testbench']=False
        cfg['steps']['reference_check']=False
        try:
            data=build_project(cv,cell_paths,folder/'designs',cfg,False,False)
            analysis=data['analysis']
            row={'name':label,'status':'PASS','process':data['process'],
                 'strategy':cfg.get('repeaters',{}).get('strategy','none') if cfg.get('repeaters',{}).get('enabled') else 'none',
                 'estimated_path_ns':analysis['max_path_ns'],'load_violations':analysis['cap_violations'],
                 'inserted_buffers':data['repeater_count'],'mapped_gate_instances':data['lowered_instances'],
                 'formal_equivalence':data['formal_equivalence']['status'],
                 'workspace':data['workspace']}
        except Exception as exc:
            row={'name':label,'status':'ERROR','error':str(exc)[:700],
                 'process':cfg.get('process',{}).get('id','unknown')}
        results.append(row)
    complete=[row for row in results if row['status']=='PASS']
    if not complete:raise CircuitError('Every comparison variant failed; see errors in profiles/libraries')
    (folder/'comparison.json').write_text(json.dumps({'source':Path(cv).name,'variants':results,
        'limitations':'Estimated cell delay only. No extracted routing/RC, area signoff or timing constraints. Missing Liberty data is reported as null, never as zero.'},indent=2)+'\n')
    fields=['name','status','process','strategy','estimated_path_ns','load_violations','inserted_buffers','mapped_gate_instances','formal_equivalence','workspace','error']
    with (folder/'comparison.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for row in results:w.writerow(row)
    (folder/'README.md').write_text('# LogicForge process and buffering comparison\n\n'
        'Results are **pre-layout estimates**, not silicon measurements or SPICE simulation.\n\n'
        'All variants start with the same CircuitVerse file. Check voltage, corner, library characterization, load assumptions and input slew before treating delay numbers as comparable.\n\n'
        'The generated `comparison.csv` and `comparison.json` include failures rather than silently dropping them. '
        'Each successful design in `designs/` has its own workspace README.\n')
    bundle=out/(folder.name+'.zip')
    with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED) as z:
        for item in folder.rglob('*'):
            if item.is_file():z.write(item,item.relative_to(out))
    return {'status':'PARTIAL' if len(complete)<len(results) else 'PASS','comparison_folder':str(folder),'zip':str(bundle),'variants':results,
            'note':'No SPICE runs; inspect individual workspaces to simulate actual selected process/corner.'}


def package_existing(workspace,out=None,include_waveforms=False):
    """Zip a hand-edited workspace without rerunning conversion or simulation."""
    root=_workspace(workspace)
    parent=Path(out).expanduser().resolve() if out else root.parent
    parent.mkdir(parents=True,exist_ok=True)
    destination=parent/(root.parent.name+'_Workspace_snapshot.zip')
    if destination.exists():
        destination=parent/(root.parent.name+'_Workspace_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'.zip')
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*')):
            if not f.is_file() or f.is_symlink() or '.git' in f.parts:continue
            if not include_waveforms and ('simulation_results' in f.parts and f.suffix not in ('.md','.gitkeep')):continue
            z.write(f,Path(root.parent.name)/'workspace'/f.relative_to(root))
    return {'status':'PASS','zip':str(destination),'note':'Snapshot of existing files; no logic or electrical verification is performed by packaging.'}


def prove_existing_schematic(workspace,cv=None,write_report=True):
    """Re-read an existing *LogicForge-generated* .sch after hand edits.

    Only xgNNNNN gates from the saved mapping manifest are covered. This is
    not a generic transistor-level proof and does not use the historical proof.
    """
    from .equivalence import prove_exported_schematic, prove_exported_hierarchy
    root=_workspace(workspace);docs=root/'docs';sch=root/'sch'
    mapping=_read_json(docs/'cell_mapping.json')
    if not mapping:raise CircuitError('Missing docs/cell_mapping.json; this check requires a LogicForge mapping manifest. Use expected CSV + waveform for arbitrary hand-built projects.')
    if not cv:
        sources=list((root/'original_uploads').glob('*.cv'))
        if len(sources)!=1:raise CircuitError('Provide --cv; no unique original CV found under original_uploads/')
        cv=sources[0]
    c=parse_cv(cv)
    gate_symbols={kind:Path(meta['symbol']).stem for kind,meta in mapping.items()}
    pinmaps={}
    for kind,meta in mapping.items():
        stem=gate_symbols[kind]
        path=sch/(stem+'.sym')
        if not path.exists():raise CircuitError('Missing mapped symbol '+str(path))
        pinmaps[stem]={'coords':legacy.extract_pins(path),'spec':meta['pin_mapping']}
    names=list(sch.glob('*_custom.sch'))
    if not names:raise CircuitError('No generated *_custom.sch in sch/')
    top_name=slug((_read_json(docs/'config.json',{}) or {}).get('project_name') or c.name)+'_custom.sch'
    top=sch/top_name
    if not top.exists() and len(names)==1:top=names[0]
    if not top.exists():raise CircuitError('Specify original project name correctly; cannot locate top-level .sch')
    if getattr(c,'hierarchy',None):
        result=prove_exported_hierarchy(c,root,gate_symbols,pinmaps)
    else:
        gates=re.findall(r'^C \{([^}]+\.sym)\} [-\d.]+ [-\d.]+ 0 0 \{name=xg(\d+)\}',top.read_text(),re.M)
        if not gates:raise CircuitError('No LogicForge xgNNNNN gate instances found; this proof cannot verify a hand-drawn transistor netlist')
        total=max(int(idx) for _,idx in gates)
        if len(gates)!=total:raise CircuitError('Missing or repeated xg gate instance numbers')
        parts=[None]*total
        reverse={symbol:kind for kind,symbol in gate_symbols.items()}
        for ref,number in gates:
            stem=Path(ref).stem
            if stem not in reverse:raise CircuitError('Gate uses unrecognized mapped symbol: '+stem)
            kind=reverse[stem];pins=pinmaps[stem]['spec']['inputs']
            parts[int(number)-1]=(kind,[0]*len(pins),0)
        result=prove_exported_schematic(c,top,parts,gate_symbols,pinmaps)
    result['source']=str(Path(cv).resolve());result['schematic']=str(top)
    result['note']='Fresh ideal-gate comparison of existing saved .sch wiring, not cell transistor behavior or SPICE timing.'
    if write_report:
        target=docs/'formal_equivalence_recheck.json'
        target.write_text(json.dumps(result,indent=2)+'\n');result['report_path']=str(target)
    return result
