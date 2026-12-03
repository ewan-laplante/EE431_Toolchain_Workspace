#!/usr/bin/env python3
"""DRC-checked 16-bit extension placement over the exact 8-bit Magic macro.

The placed 54-gate lower design is copied and its two internalized port exports
are removed (conductor/label remain). 75 upper gates are then added by Magic.
This tool does not claim any 16-bit signals are routed or LVS-matched.
"""
from __future__ import annotations
import argparse, collections, csv, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
WORK=HERE.parent.parent
LOWER=WORK/'magic'/'blocks'/'lower8'
RC=Path('/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc')
CELLS=('AND','OR','XOR','NAND','NOR','inverter')
CELL_MAP={'AndGate':'AND','OrGate':'OR','XorGate':'XOR'}
TOP='Sklansky_16bit_Combined'
LOWER_TOP='Sklansky_8bit_Combined'
FIELDS=('magic_instance','cell','logic_output','input_a','input_b','origin','xschem_instance','stage','row','x_um','y_um','cv_label','depth_csv')

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def need(b,msg):
    if not b:raise ValueError(msg)

def clean(value):
    value=value.replace('&','_and_').replace(':','_')
    return re.sub('_+','_',re.sub('[^A-Za-z0-9_]','_',value)).strip('_')

def read_rows():
    with (LOWER/'placement_map.csv').open(newline='') as f:low=list(csv.DictReader(f))
    with (WORK/'docs'/'circuitverse_gate_connections.csv').open(newline='') as f:up=list(csv.DictReader(f))
    need(len(low)==54 and len(up)==75,'Expected 54 verified lower gates + 75 extension gates')
    need(all(r['gate_type'] in CELL_MAP for r in up),'Unexpected 16-bit gate type')
    lower={r['magic_instance']:r['cell'] for r in low}
    need(len(lower)==54,'Duplicate source gate names')
    extension=[]
    for r in up:
        extension.append({'magic_instance':'U16_'+clean(r['xschem_output_net']),
                          'cell':CELL_MAP[r['gate_type']],
                          'logic_output':r['xschem_output_net'],
                          'input_a':r['input_1'],'input_b':r['input_2'],
                          'origin':'upper8','cv_label':r['circuitverse_label'],
                          'depth_csv':r['logic_depth'], 'stage':int(r['logic_depth'])})
    rows=low+extension
    need(len({r['magic_instance'] for r in rows})==129,'Duplicate physical instance names')
    need(len({r['logic_output'].lower() for r in rows})==129,'Duplicate driven logical net')
    produced={r['logic_output'] for r in rows}
    expected_out={f'S{i}' for i in range(16)}|{'Cout'}
    for r in rows:
        for k in ('input_a','input_b'):
            name=r[k]
            need(name in produced or name in {f'{ab}{i}' for ab in 'AB' for i in range(16)},
                 f'Gate {r["logic_output"]} has undriven input {name}')
    need(expected_out.issubset(produced),'S0-S15/Cout must all be driven')
    need(any('G7_0' in (r['input_a'],r['input_b']) for r in extension),
         'Upper extension must consume lower8 G7_0')
    return low,extension

def match_schematic(ext):
    sch=(WORK/'sch'/'Sklansky_16bit_extension_custom_SKY130.sch').read_text()
    full=(WORK/'sch'/'Sklansky_16bit_custom_SKY130.sch').read_text()
    need('name=xLOW8' in full and 'name=xUP8' in full,'Full Xschem 16-bit hierarchy missing')
    need('lab=G7_0' in full,'Missing cross-block G7_0 in full 16-bit Xschem')
    insts=re.findall(r'^C \{(AND|OR|XOR)\.sym\}\s+(-?\d+)\s+(-?\d+).*?\{name=(xg\d+)\}',sch,re.M)
    need(len(insts)==75,'Expected 75 gate instances in upper Xschem')
    labels=collections.defaultdict(list)
    for a,b,c,d,name in re.findall(r'^N\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+\{lab=([^}\s]+)',sch,re.M):
        labels[(int(a),int(b))].append(name)
        labels[(int(c),int(d))].append(name)
    used=set()
    for typ,x,y,name in insts:
        x,y=int(x),int(y)
        candidates=[r for r in ext if r['cell']==typ and r['logic_output'] in labels[(x+150,y)]]
        need(len(candidates)==1,f'Xschem mapping ambiguous at {name}: {candidates}')
        r=candidates[0]
        need(r['magic_instance'] not in used,f'Duplicate Xschem mapping for {r["logic_output"]}')
        need(r['input_a'] in labels[(x-150,y-20)] and r['input_b'] in labels[(x-150,y)],
             f'Schematic and CSV differ for {r["logic_output"]}')
        used.add(r['magic_instance'])
        r['xschem_instance']=name
    need(len(used)==75,'Not all 75 upper Xschem gates mapped')

def instances(path):
    result={};pending=None
    for line in Path(path).read_text().splitlines():
        b=line.split()
        if len(b)>=3 and b[0]=='use':pending=(b[1],b[2])
        elif pending and len(b)==7 and b[0]=='transform':
            cell,name=pending;need(name not in result,'Duplicate placed instance '+name)
            result[name]=(cell,*(int(x) for x in b[1:]));pending=None
    return result

def internalize_lower_ports(s):
    # Do not delete physical metal or rlabel; only export metadata for the two
    # intermediate 8-bit outputs is removed. This matches the full-16 hierarchy.
    lines=s.splitlines(keepends=True);out=[];removed=collections.Counter();i=0
    while i<len(lines):
        line=lines[i];b=line.split()
        if len(b)>=8 and b[0]=='rlabel' and b[-1] in {'G7_0','P7_0'}:
            out.append(line)
            if i+1<len(lines) and lines[i+1].strip().startswith('port '):
                removed[b[-1]]+=1;i+=2;continue
        out.append(line) if not (len(b)>=8 and b[0]=='rlabel' and b[-1] in {'G7_0','P7_0'}) else None
        i+=1
    need(dict(removed)=={'G7_0':1,'P7_0':1},
         'Expected exactly two exported lower8 intermediate ports: '+str(dict(removed)))
    return ''.join(out)

def max_coord(mag):
    xmax=0
    for ln in mag.splitlines():
        b=ln.split()
        if b and b[0]=='rect' and len(b)==5:xmax=max(xmax,int(b[3]))
        if b and b[0]=='box' and len(b)==5:xmax=max(xmax,int(b[3]))
    return xmax

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--start-x-um',type=int,help='Override auto start coordinate; must be right of lower8 geometry')
    ap.add_argument('--pitch-x-um',type=int,default=175)
    ap.add_argument('--pitch-y-um',type=int,default=105)
    ap.add_argument('--prepare-only',action='store_true')
    ap.add_argument('--magicrc',type=Path,default=RC)
    args=ap.parse_args()
    need((LOWER/'import_manifest.json').is_file(),
         'Import the verified 8-bit layout first: python3 magic/pnr16/import_verified_8bit.py')
    source=LOWER/(LOWER_TOP+'.mag')
    need(source.is_file(),'Verified 8-bit seed missing')
    manifest=json.loads((LOWER/'import_manifest.json').read_text())
    need(manifest['status']=='IMPORTED_DRC_0_LVS_MATCH' and sha(source)==manifest['lower_layout_sha256'],
         'Imported 8-bit macro changed since verification')
    old=instances(source)
    low,ext=read_rows();match_schematic(ext)
    need(len(old)==54 and old=={r['magic_instance']:(r['cell'],*old[r['magic_instance']][1:]) for r in low},
         'Source physical gates differ from imported 8-bit placement mapping')
    need(args.pitch_x_um>=130 and args.pitch_y_um>=75,'Unsafe pitch, require at least 130x75um')
    text=source.read_text()
    right=max_coord(text)//100
    start=args.start_x_um or ((right+351)//10)*10
    need(start>=right+250,'New placement must be >=250um right of existing top-level metal')
    groups=collections.defaultdict(list)
    for r in ext:groups[r['stage']].append(r)
    for stage,group in sorted(groups.items()):
        for index,r in enumerate(sorted(group,key=lambda r:r['logic_output'])):
            r['x_um']=start+(stage-1)*args.pitch_x_um
            r['y_um']=(len(group)-1-index)*args.pitch_y_um
            r['row']=index
    dest=args.output.resolve()
    need(not dest.exists(),'Output already exists: '+str(dest))
    dest.mkdir(parents=True)
    for cell in CELLS:
        master=LOWER/(cell+'.mag')
        need(master.is_file() and sha(master)==manifest['masters_sha256'][cell],
             'Verified 8-bit master changed: '+cell)
        shutil.copy2(master,dest/(cell+'.mag'))
    (dest/(TOP+'.mag')).write_text(internalize_lower_ports(text))
    tcl=[f'load {TOP}']
    for r in ext:
        x,y=r['x_um'],r['y_um']
        tcl+= [f'box values {x}um {y}um {x+1}um {y+1}um',
                f'set inst [getcell {r["cell"]} child ll parent ll]',
                'if {$inst eq ""} { error "Could not instantiate custom gate" }',
                f'identify {r["magic_instance"]}']
    tcl+=[f'save {TOP}','select top cell','expand','drc style drc(full)',
          f'box values -500um -200um {start+16*args.pitch_x_um+1000}um 2700um',
          'drc check','drc catchup','puts "SIXTEEN_PLACEMENT_DRC=[drc list count total]"',
          'quit -noprompt','']
    (dest/'place_extension.tcl').write_text('\n'.join(tcl))
    with (dest/'placement_map.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS);writer.writeheader()
        writer.writerows({k:r.get(k,'') for k in FIELDS} for r in low+ext)
    result={'status':'PREPARED','top':TOP,'lower8_sha256':sha(source),'preserved_gates':54,
            'new_gates':75,'total_gates':129,'upper_xschem_gates':75,'start_x_um':start,
            'old_extent_right_um':right,'upper_extension_sha256':sha(WORK/'sch'/'Sklansky_16bit_extension_custom_SKY130.sch')}
    if not args.prepare_only:
        need(shutil.which('magic') is not None and args.magicrc.is_file(),'Magic + SKY130 rc missing in Docker')
        with (dest/'placement.log').open('w') as f:
            p=subprocess.run(['magic','-dnull','-noconsole','-rcfile',str(args.magicrc)],
                             cwd=dest,input='\n'.join(tcl),text=True,stdout=f,
                             stderr=subprocess.STDOUT,timeout=600)
        output=(dest/'placement.log').read_text()
        values=re.findall(r'SIXTEEN_PLACEMENT_DRC=(\d+)',output)
        need(p.returncode==0 and values and values[-1]=='0',
             'Magic placement DRC failed; inspect '+str(dest/'placement.log'))
        new=instances(dest/(TOP+'.mag'))
        need(len(new)==129,'Magic did not save 129 instances')
        need(all(new.get(name)==v for name,v in old.items()),'Existing 54 placements changed')
        need(all(new.get(r['magic_instance'],('',))[0]==r['cell'] for r in ext),
             'Missing/mismatched extension cells')
        result['status']='PLACED_129_DRC_0'
    (dest/'placement_manifest.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['status']+': 54 verified lower gates retained, 75 upper gates prepared/placed')
    print('Run:',dest)

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,TimeoutError,subprocess.TimeoutExpired) as ex:
        print('PLACEMENT STOPPED:',ex,file=sys.stderr)
        raise SystemExit(2)
