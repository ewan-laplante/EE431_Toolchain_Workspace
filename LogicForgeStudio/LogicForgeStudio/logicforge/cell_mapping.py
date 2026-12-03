"""Resolve per-gate custom/standard cell choices and build locally usable symbols.

A standard cell is a documented SPICE .subckt, never a guessed transistor circuit.
The generated symbol's spice_pin order exactly follows the source .subckt header.
"""
import collections
import hashlib
import re
from pathlib import Path
from .circuit import CircuitError
from .processes import default_standard_cell

SUBCKT=re.compile(r'(?i)^\s*\.subckt\s+(\S+)\s+(.+)$')


def read_spice_library(files):
    """Return cell -> (port sequence, source file). Detect name collisions."""
    found={}
    for item in files:
        p=Path(item).expanduser().resolve()
        if not p.is_file():raise CircuitError(f'Standard-cell SPICE file not found: {p}')
        if p.suffix.lower() not in ('.spice','.sp','.spi','.cdl','.cir','.ckt'):
            raise CircuitError(f'Expected SPICE/CDL subcircuit file: {p}')
        with p.open(errors='replace') as f:
            active=None
            for raw in f:
                line=raw.strip()
                if not line or line.startswith('*'):continue
                if line.startswith('+') and active:
                    active[1].extend(line[1:].strip().split())
                    continue
                if active:
                    cell,ports=active
                    cut=next((i for i,s in enumerate(ports) if s.lower().startswith('params:') or s.lower()=='parameters'),len(ports))
                    ports=ports[:cut]
                    if cell in found:
                        raise CircuitError(f'Duplicate SPICE .subckt {cell} in {found[cell][1]} and {p}')
                    found[cell]=(ports,p)
                    active=None
                match=SUBCKT.match(line)
                if match:
                    active=(match.group(1),match.group(2).split())
            if active:
                cell,ports=active
                cut=next((i for i,s in enumerate(ports) if s.lower().startswith('params:')),len(ports))
                if cell in found:raise CircuitError(f'Duplicate SPICE cell {cell}')
                found[cell]=(ports[:cut],p)
    return found


def symbol_for_spice(dest:Path,cell:str,ports:list[str],inputs:list[str],output:str,supplies:dict[str,str]):
    """Generate a local primitive symbol, mapping port numbers to SPICE order."""
    if any(pin not in ports for pin in inputs+[output]):
        raise CircuitError(f'{cell}: input/output mapping not in .subckt ports {ports}')
    allowed=set(inputs+[output]+list(supplies))
    missing=[pin for pin in ports if pin not in allowed]
    if missing:raise CircuitError(f'{cell}: unmapped SPICE ports {missing}; supply_map or tie_pins required')
    if len(set(ports))!=len(ports):raise CircuitError(f'{cell}: repeated .subckt port name')
    token='STD_'+re.sub('[^A-Za-z0-9_]+','_',cell)
    if len(token)>90:token=token[:75]+'_'+hashlib.sha1(cell.encode()).hexdigest()[:12]
    half=max(170,55*max(len(inputs),len(supplies),1))
    lines=['v {xschem version=3.4.4 file_version=1.2}\nG {}\n',
           f'K {{type=primitive\nformat="@name @pinlist {cell}"\ntemplate="name=x1"\n}}\n',
           'V {}\nS {}\nE {}\n',
           f'L 4 -200 -{half} 200 -{half} {{}}\nL 4 200 -{half} 200 {half} {{}}\n',
           f'L 4 200 {half} -200 {half} {{}}\nL 4 -200 {half} -200 -{half} {{}}\n',
           f'T {{{cell}}} -188 {-half+18} 0 0 .32 .32 {{}}\n']
    coords={}
    left=inputs;right=[output];other=[x for x in ports if x not in inputs+[output]]
    for group,side,direction in ((left,'left','in'),(right,'right','out'),(other,'bottom','inout')):
        for i,pin in enumerate(group):
            if side=='left':x,y=-250,(i-(len(group)-1)/2)*90
            elif side=='right':x,y=250,0
            else:x,y=(i-(len(group)-1)/2)*92,half+70
            x=int(x);y=int(y);coords[pin]=(x,y)
            lines.append(f'B 5 {x-3} {y-3} {x+3} {y+3} {{name={pin} dir={direction} spice_pin={ports.index(pin)+1}}}\n')
            if side=='left':lines.append(f'L 4 -250 {y} -200 {y} {{}}\n')
            elif side=='right':lines.append(f'L 4 200 {y} 250 {y} {{}}\n')
            else:lines.append(f'L 4 {x} {half} {x} {y} {{}}\n')
            lines.append(f'T {{{pin}}} {x+7 if side!="right" else x-85} {y-13} 0 0 .26 .26 {{}}\n')
    (dest/f'{token}.sym').write_text(''.join(lines))
    return token,coords


def map_config_for(kind,config,process):
    mapping=config.get('gate_implementations',{})
    if not isinstance(mapping,dict):raise CircuitError('gate_implementations must be an object')
    item=mapping.get(kind)
    if item is None:
        legacy={'AndGate':'AND','OrGate':'OR','XorGate':'XOR','NandGate':'NAND',
                'NorGate':'NOR','NotGate':'Inverter','XnorGate':'XNOR','Buffer':'BUF'}
        item={'source':'custom','cell':config.get('cell_map',{}).get(kind,legacy[kind])}
    if not isinstance(item,dict):raise CircuitError(f'Invalid implementation for {kind}')
    mode=item.get('source','custom')
    if mode not in ('custom','standard'):raise CircuitError(f'Invalid source {mode} for {kind}')
    if mode=='standard':
        item={'cell':default_standard_cell(kind,process),**item}
    if not item.get('cell'):
        raise CircuitError(f'{kind}: choose a cell for the {mode} implementation')
    return item


def validate_gate_sources(parts,config,process,custom,spice_cells,sch_dir):
    """Explicit per-gate selection; no custom .sym without corresponding .sch."""
    needed={kind for kind,_,_ in parts}
    implementation={};pinmaps={};used_libs=set();manifest={}
    for kind in sorted(needed):
        spec=map_config_for(kind,config,process)
        source=spec.get('source','custom');name=spec['cell']
        if source=='custom':
            if name not in custom:
                raise CircuitError(f'{kind}: custom {name}.sym AND {name}.sch are required; supply both files')
            # Custom pins configured at library-cell level or per-gate.
            pins={**(spec.get('pins') or {}),**config.get('cell_pins',{}).get(name,{})}
            if not pins:
                pins={'inputs':['A'] if kind in ('NotGate','Buffer') else ['A','B'],
                      'output':'Y','vdd':'VDD','gnd':'GND'}
            from .xschem_primitives import extract_pins
            coords=extract_pins(custom[name]['.sym'])
            missed=set(pins['inputs']+[pins['output']])-set(coords)
            if missed:raise CircuitError(f'{name}.sym missing pin(s): {sorted(missed)}')
            if len(pins['inputs'])!=(1 if kind in ('NotGate','Buffer') else 2):
                raise CircuitError(f'{kind}: custom cell must map to {1 if kind in ("NotGate","Buffer") else 2} input pins')
            stem=name
            pinmaps[stem]={'coords':coords,'spec':pins,'source':'custom'}
        else:
            if name not in spice_cells:
                raise CircuitError(f'{kind}: standard cell {name} not found in supplied SPICE .subckt libraries')
            ports,sourcepath=spice_cells[name]
            inputs=spec.get('inputs') or (['A'] if kind in ('NotGate','Buffer') else ['A','B'])
            output=spec.get('output','X' if process['id']=='sky130A' else 'Z')
            supplies={**process.get('supply_map',{}),**spec.get('supply_map',{})}
            if not supplies and len(ports)>len(inputs)+1:
                raise CircuitError(f'{name}: provide supply_map for non-I/O pins {ports}')
            stem,coords=symbol_for_spice(sch_dir,name,ports,inputs,output,supplies)
            pinmaps[stem]={'coords':coords,'spec':{'inputs':inputs,'output':output,
                            'supplies':{pin:signal for pin,signal in supplies.items() if pin in coords}},'source':'standard'}
            used_libs.add(sourcepath)
        implementation[kind]=stem
        manifest[kind]={'mode':source,'cell':name,'symbol':stem+'.sym',
                        'pin_mapping':pinmaps[stem]['spec']}
    return implementation,pinmaps,used_libs,manifest
