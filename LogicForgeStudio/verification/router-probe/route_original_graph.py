from pathlib import Path
import json, shutil, sys
from logicforge.physical_router import place_route
from logicforge.physical_verify import extracted_connectivity, magic_runner, process_directory, tool_environment, netgen_lvs

bits = int(sys.argv[1])
base = Path(__file__).resolve().parent.parent
original = json.loads((base/f'baseline-{bits}bit/reference-connectivity.json').read_text())
root = base/f'router-development-{bits}bit'
magic = root/'magic'
magic.mkdir(parents=True, exist_ok=True)
for cell in ['AND','OR','XOR','NAND','NOR','inverter']:
    shutil.copy2(base/'router-probe'/(cell+'.mag'), magic/(cell+'.mag'))
shutil.copy2(base/f'baseline-{bits}bit/reference.spice',root/'reference.spice')
graph={'instances': [{'cell':i['subcircuit'], 'physical_pins': {k:k for k in i['pins']}, **i}
                     for i in original['instances']],
       'ports': [{'name':n,'net':n,'direction':{'ipin':'input','opin':'output','iopin':'bidirectional'}[p]}
                 for n,p in original['ports'].items()],
       'power': {'power':'VDD','ground':'GND'}}
pdk=process_directory('sky130A')
env=tool_environment(root,pdk)
runner=magic_runner(pdk,env)
route=place_route(root, graph, {}, runner, extracted_connectivity, lambda *a, **kw: print(a, kw, flush=True))
print(route['nets'], 'nets routed', flush=True)
result=netgen_lvs(magic,pdk,env,layout_file='layout.spice',layout_top=route['top'],
                  reference_file='../reference.spice',reference_top=original['top'])
print(result, flush=True)
