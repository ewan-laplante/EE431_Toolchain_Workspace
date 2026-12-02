#!/usr/bin/env python3
"""Non-destructive SKY130 Magic single-net route experiment.

Uses actual named 22-gate placement and cell records. Generates a Tcl geometry
trial for one user-selected existing signal net. Not a verified autorouter:
run Magic DRC and extracted connectivity before relying on its wires.
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TOP = 'Sklansky_4bit_Placed'
CELL_NAMES = ['AND', 'OR', 'XOR', 'NAND', 'NOR', 'inverter']
SCALE = 100  # Input .mag records have 100 units per um for this saved placement.


@dataclass(frozen=True)
class Label:
    layer: str
    name: str
    x1: int
    y1: int
    x2: int
    y2: int


@dataclass(frozen=True)
class Placement:
    cell: str
    name: str
    a: int
    b: int
    tx: int
    c: int
    d: int
    ty: int

    def world(self, x: int, y: int) -> tuple[int, int]:
        return (self.a * x + self.b * y + self.tx, self.c * x + self.d * y + self.ty)


@dataclass(frozen=True)
class Terminal:
    net: str
    inst: str
    pin: str
    layer: str
    x: int
    y: int
    label_x: int
    label_y: int
    cell: str


def read_placement(path: Path) -> dict[str, Placement]:
    ans = {}
    pending = None
    for line in path.read_text().splitlines():
        bits = line.split()
        if len(bits) >= 3 and bits[0] == 'use':
            pending = (bits[1], bits[2])
        elif pending and len(bits) == 7 and bits[0] == 'transform':
            cell, name = pending
            if name in ans:
                raise ValueError(f'Duplicate placed instance {name}')
            ans[name] = Placement(cell, name, *(int(x) for x in bits[1:]))
            pending = None
    if len(ans) != 22:
        raise ValueError(f'Expected 22 placed instances, got {len(ans)}')
    return ans


def read_layout(path: Path):
    labels: dict[str, list[Label]] = defaultdict(list)
    rectangles: dict[str, list[tuple[int,int,int,int]]] = defaultdict(list)
    layer = None
    for line in path.read_text().splitlines():
        bits = line.split()
        if not bits:
            continue
        if line.startswith('<< '):
            layer = line[3:-3].strip()
        elif bits[0] == 'rect' and len(bits) == 5 and layer:
            rectangles[layer].append(tuple(int(p) for p in bits[1:]))
        elif bits[0] == 'rlabel' and len(bits) >= 8:
            x1,y1,x2,y2 = (int(n) for n in bits[2:6])
            label = Label(bits[1], ' '.join(bits[7:]), x1,y1,x2,y2)
            labels[label.name].append(label)
    return labels, rectangles


def locate_contact(label: Label, rects) -> tuple[int,int,bool]:
    """Choose a point inside *drawn* labeled layer, not necessarily on label edge."""
    cx=(label.x1+label.x2)//2
    cy=(label.y1+label.y2)//2
    shapes=rects.get(label.layer, [])
    pad=20  # nominal 0.2um center margin: not a DRC approval
    choices=[]
    for x1,y1,x2,y2 in shapes:
        if x2-x1 < 30 or y2-y1 < 30:
            continue
        xx = min(max(cx, x1+min(pad,(x2-x1)//2)),x2-min(pad,(x2-x1)//2))
        yy = min(max(cy, y1+min(pad,(y2-y1)//2)),y2-min(pad,(y2-y1)//2))
        dist = abs(xx-cx)+abs(yy-cy)
        # nearest reasonable conductor, favor rectangles that contain the label
        # or are immediately adjacent. Large offsets are rejected.
        choices.append((dist, -min(x2-x1,y2-y1), xx, yy))
    if not choices:
        return cx,cy,False
    _, _, x,y = min(choices)
    if abs(x-cx)+abs(y-cy) > 70:
        return cx,cy,False
    return x,y,True


def signal_nets(csvrows: list[dict], placements: dict[str, Placement], cell_data) -> dict[str,list[Terminal]]:
    nets = defaultdict(list)
    for row in csvrows:
        name,cell = row['magic_instance'],row['cell']
        if name not in placements or placements[name].cell != cell:
            raise ValueError(f'Placement mismatch at {name}')
        layout=cell_data[cell]
        for pin, net in [('Y',row['logic_output']),('A',row['input_a']),('B',row['input_b'])]:
            matches=layout[0].get(pin,[])
            if not matches:
                raise ValueError(f'{cell} has no physical {pin} label')
            label=matches[0]
            x,y,hasmetal=locate_contact(label,layout[1])
            if not hasmetal:
                raise ValueError(f'{cell}/{pin} has no suitable drawn {label.layer} geometry near its label')
            lx,ly=placements[name].world((label.x1+label.x2)//2,(label.y1+label.y2)//2)
            wx,wy=placements[name].world(x,y)
            nets[net].append(Terminal(net,name,pin,label.layer,wx,wy,lx,ly,cell))
    return nets


def fmtum(i:int) -> str:
    return f'{i / SCALE:.3f}um'


def boxpaint(rect:tuple[int,int,int,int], layer:str) -> list[str]:
    x1,y1,x2,y2=rect
    if x1>=x2 or y1>=y2:
        raise ValueError(f'Invalid box {rect}')
    return [f'box values {fmtum(x1)} {fmtum(y1)} {fmtum(x2)} {fmtum(y2)}', f'paint {layer}']


def square(x:int,y:int,half:int,layer:str)->list[str]:
    return boxpaint((x-half,y-half,x+half,y+half),layer)


def wire(x1:int,y1:int,x2:int,y2:int,half:int,layer:str) -> list[str]:
    if x1!=x2 and y1!=y2:
        raise ValueError(f'Non-Manhattan wire {x1,y1,x2,y2}')
    return boxpaint((min(x1,x2)-half,min(y1,y2)-half,max(x1,x2)+half,max(y1,y2)+half),layer)


def emit(net: str, points: list[Terminal], name:str) -> tuple[str,dict]:
    # One net only: horizontal Metal2 branches into one dedicated Metal3 trunk.
    # No different-net crossings exist in this experiment.
    xlo=min(p.x for p in points)
    xhi=max(p.x for p in points)
    trunk=round(((xlo+xhi)/2) / 500)*500  # nearest 5um
    ymin=min(p.y for p in points)
    ymax=max(p.y for p in points)
    cmds=[
        '# Single net proof-of-concept, NOT full-adder routed or LVS verified.',
        '# Original source cells and placement are never overwritten.',
        'load Sklansky_4bit_Placed',
        'select top cell',
        'puts "PHYSICAL_ROUTE_START: '+net+'"',
    ]
    for p in points:
        cmds += [f'# {p.inst}/{p.pin}: {p.cell} {p.layer} -> {net}']
        if p.layer == 'poly':
            # polycont connects poly to LI; viali connects LI to M1;
            # via1 connects M1 to M2. DRC must confirm that the site is legal.
            cmds += square(p.x,p.y,17,'polycont')
            cmds += square(p.x,p.y,18,'viali')
        elif p.layer == 'locali':
            cmds += square(p.x,p.y,18,'viali')
        elif p.layer == 'metal1':
            pass
        else:
            raise ValueError(f'Cannot escape {p.layer} for {p.inst}/{p.pin}')
        cmds += square(p.x,p.y,20,'metal1')
        cmds += square(p.x,p.y,18,'via1')
        cmds += square(p.x,p.y,22,'metal2')
        cmds += wire(p.x,p.y,trunk,p.y,10,'metal2')
        cmds += square(trunk,p.y,27,'metal2')
        cmds += square(trunk,p.y,20,'via2')
        cmds += square(trunk,p.y,27,'metal3')
    cmds += wire(trunk,ymin,trunk,ymax,15,'metal3')
    cmds += [
        f'save {name}',
        'select top cell',
        'expand',
        'drc style drc(full)',
        'drc catchup',
        f'puts "PHYSICAL_ROUTE_DRC_ERRORS: [drc list count total]"',
        'puts "PHYSICAL_ROUTE_END: '+net+'"',
        'quit -noprompt',
    ]
    report = {'net': net, 'trunk_x_um': trunk/SCALE, 'candidate': name+'.mag',
              'terminals':[{'instance':p.inst,'pin':p.pin,'cell':p.cell,'layer':p.layer,
                            'x_um':p.x/SCALE,'y_um':p.y/SCALE} for p in points],
              'routing_layers':['metal2','metal3'], 'source_cells_changed':False,
              'full_routing_complete':False,'signal_connectivity_verified':False,
              'power_routed':False,'top_level_io_routed':False}
    return '\n'.join(cmds)+'\n', report


def new_run_dir(base:Path) -> Path:
    base.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
    for i in range(100):
        p=base/(f'trial_{stamp}' if i==0 else f'trial_{stamp}_{i}')
        if not p.exists():
            p.mkdir()
            return p
    raise ValueError('Unable to allocate output directory')


def main(argv=None):
    ap=argparse.ArgumentParser(description='Isolated terminal test: route ONE signal net on the real 4-bit placement')
    ap.add_argument('--input',type=Path,default=HERE/'input',help='Directory with the user verified .mag files and placement_map.csv')
    ap.add_argument('--net',default='G0',help='Signal name from placement map (default G0)')
    ap.add_argument('--execute',action='store_true',help='Run Magic headless and report DRC (default prepare only)')
    ap.add_argument('--output',type=Path,default=HERE/'runs',help='Output base (new isolated directory per invocation)')
    args=ap.parse_args(argv)
    try:
        source=args.input.resolve()
        placed_file=source/(TOP+'.mag')
        rows=list(csv.DictReader((source/'placement_map.csv').open(newline='')))
        if len(rows)!=22:raise ValueError('Expected 22 gate rows')
        placements=read_placement(placed_file)
        data={cell:read_layout(source/(cell+'.mag')) for cell in CELL_NAMES}
        nets=signal_nets(rows,placements,data)
        if args.net not in nets:
            raise ValueError(f'Unknown net {args.net}; available: {sorted(nets)}')
        terminals=nets[args.net]
        if len(terminals)<2:
            raise ValueError(f'{args.net} is an output-only net: no inter-gate route needed')
        if not any(p.pin=='Y' for p in terminals):
            raise ValueError(f'{args.net} is an input net: top-level input ports are not implemented')
        route_name=f'{TOP}_{re.sub(r"[^A-Za-z0-9_]+","_",args.net)}_Trial'
        text,report=emit(args.net,terminals,route_name)
        out=new_run_dir(args.output.resolve())
        for path in [placed_file,source/'placement_map.csv',source/'gate_connections.csv',
                     *(source/(cell+'.mag') for cell in CELL_NAMES)]:
            if path.exists():shutil.copy2(path,out/path.name)
        (out/'route_one.tcl').write_text(text)
        report['status']='PREPARED_NOT_ELECTRICALLY_VERIFIED'
        report['input_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in [placed_file,*(source/(c+'.mag') for c in CELL_NAMES)]}
        (out/'route_report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(f'Prepared {args.net}: {len(terminals)} terminals, Metal2 branches, Metal3 trunk')
        for p in terminals:
            print(f'  {p.inst}/{p.pin}: {p.layer} @ {p.x/SCALE:.3f},{p.y/SCALE:.3f} um')
        print(f'Isolated run: {out}')
        if not args.execute:
            print('PREPARED ONLY: no conductive wires generated yet. Add --execute to call Magic.')
            return 0
        magic=shutil.which('magic')
        rc=Path('/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc')
        if not magic:
            print('ERROR: Magic executable not found. Execute in your EE431 Docker container.',file=sys.stderr)
            return 2
        if not rc.is_file():
            print(f'ERROR: SKY130 Magic RC not found: {rc}',file=sys.stderr)
            return 2
        with (out/'magic.log').open('w') as log:
            try:
                proc=subprocess.run([magic,'-dnull','-noconsole','-rcfile',str(rc)],
                                    cwd=out,input=text,text=True,stdout=log,stderr=subprocess.STDOUT,
                                    timeout=180,check=False)
            except subprocess.TimeoutExpired:
                print(f'ERROR: Magic timed out. Inspect {out/"magic.log"}',file=sys.stderr)
                return 3
        log=(out/'magic.log').read_text()
        marker=re.search(r'PHYSICAL_ROUTE_DRC_ERRORS:\s*(\d+)',log)
        report['magic_return_code']=proc.returncode
        report['drc_errors']=int(marker.group(1)) if marker else None
        report['status']='EXPERIMENTAL_MAGIC_RUN_NOT_CONNECTIVITY_VERIFIED'
        (out/'route_report.json').write_text(json.dumps(report,indent=2)+'\n')
        if proc.returncode or not marker or not (out/(route_name+'.mag')).is_file():
            print(f'ERROR: Magic failed or no saved layout. Inspect {out/"magic.log"}',file=sys.stderr)
            return 4
        print(f'Magic DRC errors on experimental single-net layout: {marker.group(1)}')
        print(f'Layout: {out/(route_name+".mag")}')
        if int(marker.group(1)):
            print('DRC NOT CLEAN: inspect the first errors in Magic and adjust pin access.')
            return 5
        print('DRC CLEAN in this trial. Electrical connection still requires extracted-netlist validation.')
        return 0
    except (ValueError,OSError,KeyError,csv.Error) as ex:
        print(f'ERROR: {ex}',file=sys.stderr)
        return 1


if __name__=='__main__':
    raise SystemExit(main())
