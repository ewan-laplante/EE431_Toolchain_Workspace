"""Geometry and pin extraction for the original 22-gate Sklansky Magic layout.

Units: 100 Magic file coordinates per micrometre for this supplied set.
Do not use this transformation for other layout libraries without verification.
"""
from __future__ import annotations
import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

SCALE = 100
TOP = "Sklansky_16bit_Combined"
CELL_NAMES = ["AND", "OR", "XOR", "NAND", "NOR", "inverter"]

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
    if len(ans) != 129:
        raise ValueError(f'Expected 129 placed instances, got {len(ans)}')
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


