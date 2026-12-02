#!/usr/bin/env python3
"""Read the two CSVs and two 8-bit schematics, preserve the routed lower 4-bit
Magic geometry, then place the exact 32-gate upper extension beside it.
This stage does not touch the source 4-bit files.
"""
import argparse, collections, csv, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
REF=HERE/'reference'
CELL_MAP={'AndGate':'AND','OrGate':'OR','XorGate':'XOR'}
CELLS=('AND','OR','XOR','NAND','NOR','inverter')
TOP='Sklansky_8bit_Combined'
LOWER='Sklansky_4bit_Power_Routed'
RC='/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def clean_name(value):
    value=value.replace('&','_and_').replace(':','_')
    return re.sub('_+','_',re.sub('[^A-Za-z0-9_]','_',value.replace(' ','_'))).strip('_')

def read_csvs():
    with (REF/'lower_gate_connections.csv').open(newline='') as f:low=list(csv.DictReader(f))
    with (REF/'upper_gate_connections.csv').open(newline='') as f:up=list(csv.DictReader(f))
    require(len(low)==22 and len(up)==32,'Expected exactly 22 lower and 32 upper gates')
    data=[]
    for r in low:
        require(r['Gate Type'] in CELL_MAP,'Unknown lower cell type')
        data.append({'magic_instance':clean_name(r['Logic Output']),'cell':CELL_MAP[r['Gate Type']],
                     'logic_output':r['Logic Output'],'input_a':r['Input A'],'input_b':r['Input B'],
                     'origin':'lower4','xschem_instance':r['Xschem Instance']})
    for r in up:
        require(r['gate_kind'] in CELL_MAP,'Unknown upper cell type')
        data.append({'magic_instance':'U_'+clean_name(r['output_net']),'cell':CELL_MAP[r['gate_kind']],
                     'logic_output':r['output_net'],'input_a':r['input1'],'input_b':r['input2'],
                     'origin':'upper4','cv_label':r['original_label'],'depth_csv':r['depth']})
    require(len(set(r['magic_instance'] for r in data))==54,'Duplicate Magic gate instance names')
    require(len(set(r['logic_output'].lower() for r in data))==54,'Duplicate driven net')
    return data

def validate_schematics(data):
    text=(REF/'upper_8bit_extension.sch').read_text()
    full=(REF/'full_8bit.sch').read_text()
    require('name=xLOW' in full and 'name=xUPPER' in full,'Full 8-bit Xschem does not instantiate lower+upper blocks')
    require('Sklansky_4bit_custom_SKY130.sym' in full and 'Sklansky_8bit_extension_custom_SKY130.sym' in full,
            'Expected two Xschem block symbols in full schematic')
    for crossing in ('G3_0','P3_0'):
        require(len(re.findall(r'\blab='+crossing+r'\b',full))>=2,
                'Complete 8-bit Xschem must label both ends of crossing signal '+crossing)
    for net in ('G3_0','P3_0','S7','G7_0','P7_0','VDD','GND'):
        require('lab='+net in full, 'Full schematic missing interface net '+net)
    instances=re.findall(r'^C \{(AND|OR|XOR)\.sym\}\s+(-?\d+)\s+(-?\d+).*?\{name=(xe\d+)\}',text,re.M)
    require(len(instances)==32,'Upper Xschem must contain 32 gate symbols')
    outputs=collections.defaultdict(list)
    wires=re.findall(r'^N\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+\{lab=([^}\s]+)',text,re.M)
    for x1,y1,x2,y2,name in wires:
        outputs[(int(x1),int(y1))].append(name)
        outputs[(int(x2),int(y2))].append(name)
    mapping={}
    for typ,x,y,inst in instances:
        x=int(x);y=int(y)
        values=outputs.get((x+150,y),[])
        matching=[r for r in data if r['origin']=='upper4' and r['cell']==typ and r['logic_output'] in values]
        require(len(matching)==1,f'Cannot map upper Xschem {inst} type {typ} at {(x,y)}: {values}')
        row=matching[0];require('xschem_instance' not in row,'Upper Xschem gate mapped twice')
        observed_a=outputs.get((x-150,y-20),[])
        observed_b=outputs.get((x-150,y),[])
        require(row['input_a'] in observed_a and row['input_b'] in observed_b,
                f'CSV/Xschem INPUT mismatch at {inst} ({row["logic_output"]}): '
                f'CSV=({row["input_a"]},{row["input_b"]}) Xschem=({observed_a},{observed_b})')
        row['xschem_instance']=inst
        mapping[inst]=row['logic_output']
    require(len(mapping)==32,'Some upper rows unmapped')
    return mapping

def placement_records(mag):
    found={};pending=None
    for ln in mag.read_text().splitlines():
        parts=ln.split()
        if len(parts)>=3 and parts[0]=='use':pending=(parts[1],parts[2])
        elif pending and len(parts)==7 and parts[0]=='transform':
            cell,inst=pending;require(inst not in found,'Duplicate placed instance '+inst)
            found[inst]=(cell,*(int(v) for v in parts[1:]))
            pending=None
    return found

def adjust_lower_ports(text):
    # Physical conductor remains exactly as before. Only top-level Cout port
    # metadata is removed and the text of its conductor label becomes G3_0.
    lines=text.splitlines(keepends=True);out=[];found=0;removed=0
    i=0
    while i<len(lines):
        line=lines[i]
        parts=line.split()
        if len(parts)>=8 and parts[0]=='rlabel' and parts[-1]=='Cout':
            found+=1
            out.append(line[:line.rfind('Cout')]+'G3_0'+('\n' if line.endswith('\n') else ''))
            i+=1
            if i<len(lines) and lines[i].strip().startswith('port '):
                removed+=1;i+=1
            continue
        out.append(line);i+=1
    require(found==1 and removed==1,
            f'Expected exactly one exported top-level Cout label and port; found {found} labels, {removed} ports')
    require(not re.search(r'^rlabel\s+.*\sCout\s*$', ''.join(out),re.M),'Cout port remains')
    return ''.join(out)

def staged_rows(data,pitch_x,pitch_y,start_x):
    produced={r['logic_output'].lower():r for r in data}
    visiting=set();cache={}
    def stage(row):
        name=row['magic_instance']
        if name in cache:return cache[name]
        require(name not in visiting,'Cycle in 8-bit CSV at '+name)
        visiting.add(name)
        predecessors=[produced[v.lower()] for v in (row['input_a'],row['input_b']) if v.lower() in produced]
        result=1+max((stage(p) for p in predecessors),default=-1)
        visiting.remove(name);cache[name]=result
        return result
    # Extension stage offset from G3_0, P3_0 is naturally reflected by full topological depth.
    upper=[r for r in data if r['origin']=='upper4']
    stages=collections.defaultdict(list)
    for r in upper:
        r['stage']=stage(r)
        stages[r['stage']].append(r)
    smallest=min(stages)
    tallest=max(len(items) for items in stages.values())
    for st,gs in sorted(stages.items()):
        for n,r in enumerate(sorted(gs,key=lambda a:(a['logic_output'].lower(),a['xschem_instance']))):
            r['x_um']=start_x+(st-smallest)*pitch_x
            r['y_um']=(tallest-1-n)*pitch_y
            r['row']=n
    return upper

def main(argv=None):
    p=argparse.ArgumentParser(description='Place exact 32-gate upper extension against a copied routed 4-bit Magic layout')
    p.add_argument('--workspace',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--start-x',type=int,default=1400)
    p.add_argument('--pitch-x',type=int,default=175)
    p.add_argument('--pitch-y',type=int,default=105)
    p.add_argument('--magicrc',type=Path,default=Path(RC))
    args=p.parse_args(argv)
    try:
        w=args.workspace.resolve();out=args.output.resolve()
        data=read_csvs();mapping=validate_schematics(data)
        require(args.start_x>=1250 and args.pitch_x>=130 and args.pitch_y>=75,'Extension placement pitches too small')
        upper=staged_rows(data,args.pitch_x,args.pitch_y,args.start_x)
        source=w/'magic'/'blocks'/'lower4'
        require((source/(LOWER+'.mag')).is_file(),'Copied verified 4-bit layout missing: '+str(source))
        lower=placement_records(source/(LOWER+'.mag'))
        exp={r['magic_instance']:r['cell'] for r in data if r['origin']=='lower4'}
        require(set(lower)==set(exp),f'Lower 4-bit seed is not 22 named gates; missing={set(exp)-set(lower)},extra={set(lower)-set(exp)}')
        for inst,cell in exp.items():require(lower[inst][0]==cell, 'Lower cell type differs: '+inst)
        xor_sha='87f14387af3b87c3f6e626f86af68193c0177132e0034442c7f97cb9df30b152'
        for cell in CELLS:
            src=w/'magic'/'cells'/(cell+'.mag')
            legacy=source/(cell+'.mag')
            require(src.is_file() and legacy.is_file(),'Missing cell '+cell+' (need active library + lower4 copies)')
            require(sha(src)==sha(legacy),'Cell differs between 8-bit library and lower4 source: '+cell)
        require(sha(w/'magic'/'cells'/'XOR.mag')==xor_sha,'8-bit library does not use corrected XOR master')
        out.mkdir(parents=True,exist_ok=True)
        for cell in CELLS:shutil.copy2(source/(cell+'.mag'),out/(cell+'.mag'))
        (out/(TOP+'.mag')).write_text(adjust_lower_ports((source/(LOWER+'.mag')).read_text()))
        lines=['# 8-bit placement: reuse every drawn shape and 22 gate placements of verified 4-bit',
               f'load {TOP}']
        for r in upper:
            x,y=r['x_um'],r['y_um']
            lines.extend([f'box values {x}um {y}um {x+1}um {y+1}um',
                          f'set inst [getcell {r["cell"]} child ll parent ll]',
                          'if {$inst eq ""} { error "getcell failed" }',
                          f'identify {r["magic_instance"]}'])
        lines.extend([f'save {TOP}','select top cell','expand','drc style drc(full)','box values -500um -200um 4200um 1300um','drc check','drc catchup',
                      'puts "EIGHT_PLACEMENT_DRC: [drc list count total]"','quit -noprompt',''])
        tcl='\n'.join(lines)
        (out/'place_extension.tcl').write_text(tcl)
        fields=['magic_instance','cell','logic_output','input_a','input_b','origin','xschem_instance',
                'stage','row','x_um','y_um','cv_label','depth_csv']
        with (out/'placement_map.csv').open('w',newline='') as f:
            wr=csv.DictWriter(f,fields);wr.writeheader();wr.writerows({k:r.get(k,'') for k in fields} for r in data)
        manifest={'status':'PREPARED','gate_count':54,'lower_unchanged_gates':22,'upper_new_gates':32,
                  'lower_input_sha256':sha(source/(LOWER+'.mag')),
                  'xor_sha256':xor_sha,'xschem_upper_mapping':mapping,
                  'top':TOP,'changes':'Top-level Cout export converted to internal G3_0 label in a copied .mag; no original changed'}
        if not args.prepare:
            magic=shutil.which('magic');require(magic is not None,'Magic executable not installed in Docker')
            require(args.magicrc.is_file(),'Magic rcfile missing')
            with (out/'placement.log').open('w') as log:
                result=subprocess.run([magic,'-dnull','-noconsole','-rcfile',str(args.magicrc)],input=tcl,
                                      text=True,cwd=out,stdout=log,stderr=subprocess.STDOUT,timeout=300)
            contents=(out/'placement.log').read_text()
            m=re.findall(r'EIGHT_PLACEMENT_DRC:\s*(\d+)',contents)
            require(result.returncode==0 and m and m[-1]=='0','Magic placement failed; see '+str(out/'placement.log'))
            placed=placement_records(out/(TOP+'.mag'))
            require(len(placed)==54,'Magic did not save exactly 54 gates')
            for r in upper:require(r['magic_instance'] in placed and placed[r['magic_instance']][0]==r['cell'],'Upper gate missing/wrong: '+r['magic_instance'])
            for inst,old in lower.items():require(placed[inst]==old,'Lower placement modified: '+inst)
            manifest['status']='PLACED_54_DRC_0'
        (out/'placement_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        print(f'{manifest["status"]}: 22 lower preserved + 32 extension placed. RUN={out}',flush=True)
        return 0
    except (OSError,ValueError,TimeoutError,subprocess.TimeoutExpired) as ex:
        print('ERROR (placement):',ex,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
