"""Portable Xschem pin, symbol and schematic drawing primitives."""
from __future__ import annotations
from pathlib import Path
import re
from .circuit import CircuitError

HEADER='v {xschem version=3.4.4 file_version=1.2}\nG {}\nK {}\nV {}\nS {}\nE {}\n'
SYMBOL_HEADER='v {xschem version=3.4.4 file_version=1.2}\nG {}\nK {type=subcircuit\nformat="@name @pinlist @symname"\ntemplate="name=x1"\n}\nV {}\nS {}\nE {}\n'
PORT_PATTERN=re.compile(r'^B 5 ([\d.-]+) ([\d.-]+) ([\d.-]+) ([\d.-]+) \{name=([^ }]+)([^}]*)}',re.M)


def extract_pins(symbol:Path)->dict:
    pins={}
    for m in PORT_PATTERN.finditer(symbol.read_text()):
        x=(float(m.group(1))+float(m.group(3)))/2
        y=(float(m.group(2))+float(m.group(4)))/2
        pins[m.group(5)]=(int(round(x)),int(round(y)))
    if not pins:raise CircuitError(f'No Xschem B 5 pin locations found in {symbol}')
    return pins


class Drawing:
    def __init__(self,heading):
        self.lines=[HEADER,f'T {{{heading}}} 80 -380 0 0 .82 .82 {{}}\n']
        self.counter=0
    def add(self,s):self.lines.append(s)
    def wire(self,x,y,x2,y2,name):
        self.add(f'N {x} {y} {x2} {y2} {{lab={name}}}\n')
    def label(self,x,y,name):
        self.counter+=1
        self.add(f'C {{lab_pin.sym}} {x} {y} 0 0 {{name=lab{self.counter:05d} lab={name}}}\n')
    def text(self,s,x,y,scale='.48'):
        self.add(f'T {{{s}}} {x} {y} 0 0 {scale} {scale} {{}}\n')
    def port(self,name,x,y,kind):
        self.counter+=1
        self.add(f'C {{{kind}.sym}} {x} {y} 0 0 {{name=p{self.counter:04d} lab={name}}}\n')
        self.wire(x,y,x+100,y,name)
    def save(self,path):Path(path).write_text(''.join(self.lines))


def build_symbol(path:Path,title:str,inputs:list[str],outputs:list[str])->dict:
    half=max(300,((max(len(inputs),len(outputs))-1)*32)+130)
    d=[SYMBOL_HEADER,
       f'L 4 -270 -{half} 270 -{half} {{}}\nL 4 270 -{half} 270 {half} {{}}\n',
       f'L 4 270 {half} -270 {half} {{}}\nL 4 -270 {half} -270 -{half} {{}}\n',
       f'T {{{title}}} -235 {-half+24} 0 0 .55 .55 {{}}\n',
       f'T {{@name}} -235 {half-42} 0 0 .38 .38 {{}}\n']
    pos={};order=0
    for side,group in [('L',inputs),('R',outputs)]:
        for i,name in enumerate(group):
            x=-330 if side=='L' else 330
            y=-(len(group)-1)*32+i*64
            order+=1;pos[name]=(x,y)
            direction='in' if side=='L' else 'out'
            d.append(f'B 5 {x-2.5} {y-2.5} {x+2.5} {y+2.5} {{name={name} dir={direction} spice_pin={order}}}\n')
            d.append(f'L 4 {x} {y} {-270 if side=="L" else 270} {y} {{}}\n')
            lab_x=-257 if side=='L' else 258
            d.append(f'T {{{name}}} {lab_x} {y-9} 0 {0 if side=="L" else 1} .35 .35 {{}}\n')
    for name,y in [('VDD',-half-70),('GND',half+70)]:
        order+=1;pos[name]=(0,y)
        d.append(f'B 5 -2.5 {y-2.5} 2.5 {y+2.5} {{name={name} dir=inout spice_pin={order}}}\n')
        d.append(f'L 4 0 {y} 0 {-half if name=="VDD" else half} {{}}\n')
        d.append(f'T {{{name}}} 15 {y+8 if name=="VDD" else y-23} 0 0 .34 .34 {{}}\n')
    Path(path).write_text(''.join(d))
    return pos


def place_stubs(d:Drawing,origin:tuple,pins:dict,ins:list,outs:list,ground='GND'):
    bx,by=origin
    for name in ins+outs+['VDD','GND']:
        if name not in pins:raise CircuitError(f'Module symbol missing {name} pin')
        dx,dy=pins[name];x,y=bx+dx,by+dy
        if name=='VDD':xx,yy=x,y-100
        elif name=='GND':xx,yy=x,y+100
        elif name in ins:xx,yy=x-130,y
        else:xx,yy=x+130,y
        lab='0' if name=='GND' and ground=='0' else name
        d.wire(x,y,xx,yy,lab);d.label(xx,yy,lab)
