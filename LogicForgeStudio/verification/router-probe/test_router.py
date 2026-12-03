from pathlib import Path
from logicforge.physical_router import place_route
from logicforge.physical_verify import extracted_connectivity, magic_runner, process_directory, tool_environment

root = Path(__file__).resolve().parent
magic = root / 'magic'
magic.mkdir(exist_ok=True)
import shutil
cells = ['AND','OR','XOR']
for cell in ['AND','OR','XOR','NAND','NOR','inverter']:
    shutil.copy2(root/(cell+'.mag'), magic/(cell+'.mag'))
graph={'instances': [],'ports': [],'power': {'power':'VDD','ground':'GND'}}
for index, cell in enumerate(cells):
    mapping = {pin: pin for pin in (('A','Y','VDD','GND') if cell=='inverter' else ('A','B','Y','VDD','GND'))}
    pins = {pin:pin if pin in ('VDD','GND') else f'{pin}{index}' for pin in mapping}
    graph['instances'].append({'cell':cell,'name':cell,'physical_pins': mapping,'pins':pins})
    graph['ports'] += [{'name':net,'net':net,'direction':'output' if pin=='Y' else 'input'}
                       for pin,net in pins.items() if pin not in ('VDD','GND')]
for net in ('VDD','GND'):
    graph['ports'].append({'name':net,'net':net,'direction':'bidirectional'})
pdk=process_directory('sky130A')
print(place_route(root, graph, {}, magic_runner(pdk, tool_environment(root,pdk)), extracted_connectivity, lambda *a, **kw: print(a, kw)))
