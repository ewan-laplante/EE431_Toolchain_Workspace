"""Process-independent configuration and verified standard-cell mapping hints.

Profiles are configuration presets; a valid foundry PDK and supplied cell SPICE
are still needed for a runnable transistor-level simulation.
"""
from pathlib import Path
import os
from .circuit import CircuitError

GATES = ('AndGate','OrGate','XorGate','NandGate','NorGate','NotGate','XnorGate','Buffer')
LIB_NAMES = {'AndGate':'and2_1','OrGate':'or2_1','XorGate':'xor2_1',
             'NandGate':'nand2_1','NorGate':'nor2_1','NotGate':'inv_1',
             'XnorGate':'xnor2_1','Buffer':'buf_1'}
PROCESSES = {
 'sky130A': {'label':'SkyWater SKY130 (1.8 V)','pdk':'sky130A','voltage':1.8,
             'corner':'tt','model_relative':'libs.tech/ngspice/sky130.lib.spice',
             'standard_prefix':'sky130_fd_sc_hd__',
             'supply_map':{'VPWR':'VDD','VGND':'GND','VPB':'VDD','VNB':'GND'},
             'standard_supply':('VPWR','VGND','VPB','VNB')},
 'gf180mcuD': {'label':'GlobalFoundries GF180MCU (5 V 7-track)','pdk':'gf180mcuD','voltage':5.,
             'corner':'typical','model_relative':'libs.tech/ngspice/gf180mcu.lib.spice',
             'standard_prefix':'gf180mcu_fd_sc_mcu7t5v0__',
             'supply_map':{'VDD':'VDD','VSS':'GND','VNW':'VDD','VPW':'GND'},
             'standard_supply':('VDD','VSS','VNW','VPW')},
 'gf180mcuC': {'label':'GlobalFoundries GF180MCU (5 V 7-track, C)','pdk':'gf180mcuC','voltage':5.,
             'corner':'typical','model_relative':'libs.tech/ngspice/gf180mcu.lib.spice',
             'standard_prefix':'gf180mcu_fd_sc_mcu7t5v0__',
             'supply_map':{'VDD':'VDD','VSS':'GND','VNW':'VDD','VPW':'GND'},
             'standard_supply':('VDD','VSS','VNW','VPW')},
 'ihp-sg13g2':{'label':'IHP SG13G2 (configure models)','pdk':'ihp-sg13g2','voltage':1.2,
             'corner':'','model_relative':'','standard_prefix':'','supply_map':{},'standard_supply':()},
 'asap7': {'label':'ASAP7 (configure models)','pdk':'asap7','voltage':0.7,
           'corner':'','model_relative':'','standard_prefix':'','supply_map':{},'standard_supply':()},
 'generic': {'label':'Other / custom PDK','pdk':'','voltage':1.8,
             'corner':'','model_relative':'','standard_prefix':'','supply_map':{},'standard_supply':()},
}


def resolved_process(config):
    specified=config.get('process',{})
    if isinstance(specified,str):specified={'id':specified}
    if not isinstance(specified,dict):raise CircuitError('process must be an object')
    ident=specified.get('id','sky130A')
    if ident not in PROCESSES:raise CircuitError(f'Unknown process {ident!r}; choose a listed profile or generic')
    base=dict(PROCESSES[ident])
    base.update({k:v for k,v in specified.items() if k not in ('id','label') and v is not None})
    base['id']=ident
    try:voltage=float(base.get('voltage',1.8))
    except (ValueError,TypeError):raise CircuitError('Process voltage must be numeric')
    if not 0.2<=voltage<=7:raise CircuitError('Process voltage must be 0.2..7 V')
    base['voltage']=voltage
    if base.get('model_library'):
        model=Path(base['model_library']).expanduser()
        if not model.exists():raise CircuitError(f'Model library not found: {model}')
        base['model_library']=str(model.resolve())
    return base


def process_model_candidates(process):
    relative=process.get('model_relative')
    pdk=process.get('pdk')
    if not relative or not pdk:return []
    roots=[Path(os.environ['PDK_ROOT'])] if os.environ.get('PDK_ROOT') else []
    roots += [Path(x) for x in ('/usr/local/share/pdk','/usr/share/pdk','/opt/pdk','/opt/pdks')]
    return [root/pdk/relative for root in roots]


def default_standard_cell(kind,process):
    stem=LIB_NAMES.get(kind)
    return process.get('standard_prefix','')+stem if stem and process.get('standard_prefix') else ''
