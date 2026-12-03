from pathlib import Path
import base64
import json
from logicforge.eda_workspace import prepare_workspace
from logicforge.physical_flow import run_workflow

outer = Path(__file__).resolve().parent.parent.parent
project = outer / 'LogicForgeStudio'
for bits, source, top in [
    (8, outer / 'Sklansky_8bit_Adder/workspace', 'Sklansky_8bit_custom_SKY130'),
    (16, outer / 'Sklansky_16bit_Adder_Workspace/Sklansky_16bit_Adder/workspace',
     'Sklansky_16bit_custom_SKY130')
]:
    origin = source / 'sch'
    schematic = origin / (top + '.sch')
    dependencies = {}
    for path in [*origin.glob('*.sym'), *origin.glob('*_custom_SKY130.sch'),
                 *origin.glob('AND.sch'), *origin.glob('OR.sch'), *origin.glob('XOR.sch'),
                 *origin.glob('NAND.sch'), *origin.glob('NOR.sch'), *origin.glob('Inverter.sch'),
                 *(source / 'devices').glob('*.sym')]:
        dependencies[path.name] = path
    payload = lambda path: {'name': path.name, 'data': base64.b64encode(path.read_bytes()).decode()}
    cells = [payload(outer / 'results/16bit/magic' / (name + '.mag'))
             for name in ('AND', 'OR', 'XOR', 'NAND', 'NOR', 'inverter')]
    request = {'name': f'application-{bits}bit', 'source': 'xschem',
               'schematic': payload(schematic), 'dependencies': [payload(p) for p in dependencies.values()],
               'process': 'sky130A', 'cell_source': 'custom', 'cells': cells}
    result = prepare_workspace(request, output_root=project / 'outputs/eda')
    print('GENERATED', bits, result['workspace'], result['summary']['instances'], flush=True)
    statuses = run_workflow(result['workspace'])
    print('COMPLETE', bits, json.dumps(statuses), flush=True)
