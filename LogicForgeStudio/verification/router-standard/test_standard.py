from pathlib import Path
import shutil
from logicforge.physical_router import place_route,TAP
from logicforge.physical_verify import extracted_connectivity,magic_runner,process_directory,tool_environment,netgen_lvs
root = Path(__file__).resolve().parent
pdk = process_directory('sky130A')
cell='sky130_fd_sc_hd__and2_1'
magic=root/'magic'; magic.mkdir(exist_ok=True)
for name in (cell,TAP):
    shutil.copy2(pdk/'libs.ref/sky130_fd_sc_hd/mag'/(name+'.mag'), magic/(name+'.mag'))
ports = [{'name':n,'net':n,'direction':r} for n,r in [('A','input'),('B','input'),('Y','output'),('VDD','power'),('GND','ground')]]
graph={'instances':[{'name':'gate','cell':cell,'pins':{p['name']:p['name'] for p in ports},
                    'physical_pins': {'A':'A','B':'B','Y':'X','VDD':'VPWR','GND':'VGND'},
                    'physical_ties': {'VDD':['VPB'],'GND':['VNB']}}], 'ports':ports,
       'power': {'power':'VDD','ground':'GND'}}
settings={'cell_source':'standard','library':'sky130_fd_sc_hd'}
env=tool_environment(root,pdk)
route=place_route(root,graph,settings,magic_runner(pdk,env),extracted_connectivity, lambda *a, **k: print(a,k))
print(route)
