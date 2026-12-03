"""Process/library regression; public ISCAS'85 c17 independent NAND benchmark.
Source: OGDF project, doc/examples/layout/c17.bench
https://github.com/ogdf/ogdf/blob/master/doc/examples/layout/c17.bench
"""
import itertools, json, tempfile, unittest
from pathlib import Path
from logicforge.ai_cv import ir_to_cv
from logicforge.builder import build_project, discover_cells, get_parts, insert_repeaters, order_parts
from logicforge.cell_mapping import read_spice_library
from logicforge.circuit import CircuitError, parse_cv
from logicforge.profiles import save_profile, load_profile, all_profiles

ROOT=Path(__file__).resolve().parent.parent
CELLS=ROOT/'examples/cells'


def mini_cv(path,kind='AndGate'):
    ir={'name':'mytest','inputs':['A','B'],
        'gates':[{'id':'g','type':kind,'inputs':['A','B']}],
        'outputs':{'Y':'g'}}
    ir_to_cv(ir,path)
    return path


def std_library(path):
    path.write_text('''* synthetic standard cell netlist (only for pin-map structural tests)
.SUBCKT test_and2 A B Z VPWR VGND VPB VNB
* body provided by user PDK
.ENDS test_and2
.SUBCKT test_buf A X VPWR VGND VPB VNB
.ENDS test_buf
''')
    return path


class TechnologyTests(unittest.TestCase):
    def test_standard_only_and_symbol_pin_order(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);cv=mini_cv(p/'and.cv');lib=std_library(p/'test.spice')
            cfg={'project_name':'StandardOnly','process':{'id':'sky130A'},
                 'reference':{'type':'expressions','outputs':{'Y':'A & B'}},
                 'standard_cell_libraries':[str(lib)],
                 'gate_implementations':{'AndGate':{'source':'standard','cell':'test_and2','inputs':['A','B'],'output':'Z'}}}
            result=build_project(cv,[],p/'out',cfg)
            wr=Path(result['workspace'])
            self.assertEqual(result['process'],'sky130A')
            self.assertEqual(result['cell_count'],0)
            symbol=wr/'sch/STD_test_and2.sym'
            self.assertTrue(symbol.is_file())
            text=symbol.read_text()
            for name,pin in [('A',1),('B',2),('Z',3),('VPWR',4),('VGND',5),('VPB',6),('VNB',7)]:
                self.assertIn(f'name={name}',text)
                self.assertIn(f'spice_pin={pin}',text)
            self.assertIn('.include ../libraries/test.spice',(wr/'sch/StandardOnly_custom_tb_quick.sch').read_text())
            self.assertIn('python3 scripts/setup_libraries.py',(wr/'README.md').read_text())
            self.assertIn('standard',(wr/'docs/cell_mapping.json').read_text())

    def test_mixed_custom_standard(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);lib=std_library(p/'standard.spice')
            ir={'name':'mix','inputs':['A','B','C'],
                'gates':[{'id':'g1','type':'AndGate','inputs':['A','B']},
                         {'id':'g2','type':'XorGate','inputs':['g1','C']}],
                'outputs':{'Y':'g2'}}
            cv=p/'mix.cv';ir_to_cv(ir,cv)
            result=build_project(cv,[CELLS],p/'out',{
                'project_name':'Hybrid','process':{'id':'sky130A'},
                'reference':{'type':'expressions','outputs':{'Y':'(A & B) ^ C'}},
                'standard_cell_libraries':[str(lib)],
                'gate_implementations':{'AndGate':{'source':'standard','cell':'test_and2','inputs':['A','B'],'output':'Z'},
                                         'XorGate':{'source':'custom','cell':'XOR'}}})
            wr=Path(result['workspace'])
            content=(wr/'sch/Hybrid_custom.sch').read_text()
            self.assertIn('STD_test_and2.sym',content)
            self.assertIn('XOR.sym',content)
            self.assertTrue((wr/'sch/XOR.sch').is_file())
            self.assertEqual(result['gate_count'],2)

    def test_custom_pair_required(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);cv=mini_cv(p/'and.cv');c=p/'cells';c.mkdir()
            (c/'AND.sym').write_bytes((CELLS/'AND.sym').read_bytes())
            with self.assertRaisesRegex(CircuitError,'missing partner'):
                build_project(cv,[c],p/'out',{'reference':{'type':'expressions','outputs':{'Y':'A & B'}}})

    def test_process_hint_and_custom_process(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);cv=mini_cv(p/'and.cv')
            cfg={'project_name':'OtherProcess','process':{'id':'generic','voltage':3.3,'model_mode':'include'},
                 'reference':{'type':'expressions','outputs':{'Y':'A & B'}}}
            res=build_project(cv,[CELLS],p/'out',cfg)
            info=json.loads((Path(res['workspace'])/'docs/process.json').read_text())
            self.assertEqual(info['voltage'],3.3)
            self.assertIn('3.3 V',(Path(res['workspace'])/'README.md').read_text())

    def test_repeater_fanout_and_boolean_preservation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            gate_list=[]
            for i in range(12):gate_list.append({'id':f'z{i}','type':'AndGate','inputs':['A',f'B{i}']})
            cv=p/'fanout.cv';ir_to_cv({'name':'high-fanout','inputs':['A']+[f'B{i}' for i in range(12)],
                'gates':gate_list,'outputs':{f'Y{i}':f'z{i}' for i in range(12)}},cv)
            c=parse_cv(cv)
            parts,aliases=get_parts(c,{})
            names=dict(c.net_names)
            altered,report=insert_repeaters(parts,c.outputs.values(),3,names)
            altered=order_parts(altered,c.inputs)
            self.assertGreater(len(report),0)
            for seq in itertools.product([0,1],repeat=13):
                inp=dict(zip(c.input_pins,seq))
                expected=c.evaluate(inp)
                states={net:inp[name] for net,name in c.inputs.items()}
                for kind,ins,out in altered:
                    from logicforge.circuit import KINDS
                    states[out]=KINDS[kind][1]([states[n] for n in ins])
                self.assertEqual({name:states[net] for name,net in c.outputs.items()},expected)
            cfg={'project_name':'RepeaterDemo','reference':{'type':'netlist'},
                 'repeaters':{'enabled':True,'max_fanout':3},
                 'gate_implementations':{'Buffer':{'source':'custom','cell':'Inverter',
                       'pins':{'inputs':['A'],'output':'Y','vdd':'VDD','gnd':'GND'}}}}
            # A proper functional buffer must be provided; the lower-level graph
            # test above uses a logical Buffer. Do not map it to an inverter for SPICE.
            cfg['gate_implementations'].pop('Buffer')
            with self.assertRaisesRegex(CircuitError,'custom BUF'):
                build_project(cv,[CELLS],p/'out',cfg)

    def test_profile_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            import os
            old=os.environ.get('XDG_CONFIG_HOME');os.environ['XDG_CONFIG_HOME']=d
            try:
                name=save_profile('hybrid sky130',{'config':{'process':{'id':'sky130A'},'gate_implementations':{}},
                               'cell_dir':'/path/cells','api_key':'NEVER_SAVE'})
                self.assertIn(name,all_profiles())
                self.assertNotIn('api_key',load_profile(name))
            finally:
                if old is None:os.environ.pop('XDG_CONFIG_HOME',None)
                else:os.environ['XDG_CONFIG_HOME']=old

    def test_public_iscas85_c17(self):
        # Six-NAND network from the original public c17.bench benchmark.
        ir={'name':'ISCAS85_C17',
            'inputs':['G1gat','G2gat','G3gat','G6gat','G7gat'],
            'gates':[{'id':'G10gat','type':'NandGate','inputs':['G1gat','G3gat']},
                     {'id':'G11gat','type':'NandGate','inputs':['G3gat','G6gat']},
                     {'id':'G16gat','type':'NandGate','inputs':['G2gat','G11gat']},
                     {'id':'G19gat','type':'NandGate','inputs':['G11gat','G7gat']},
                     {'id':'G22gat','type':'NandGate','inputs':['G10gat','G16gat']},
                     {'id':'G23gat','type':'NandGate','inputs':['G16gat','G19gat']}],
            'outputs':{'G22gat':'G22gat','G23gat':'G23gat'}}
        def calc(a,b,c,d,e):
            z10=1-(a&c);z11=1-(c&d);z16=1-(b&z11);z19=1-(z11&e)
            return {'G22gat':1-(z10&z16),'G23gat':1-(z16&z19)}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);cv=p/'c17.cv';ir_to_cv(ir,cv)
            circuit=parse_cv(cv)
            for seq in itertools.product([0,1],repeat=5):
                bits=dict(zip(circuit.input_pins,seq))
                self.assertEqual(circuit.evaluate(bits),calc(*seq))
            result=build_project(cv,[CELLS],p/'out',{'project_name':'ISCAS_C17',
                'reference':{'type':'netlist'},'testbench':{'full_max_input_bits':5}})
            self.assertEqual(result['gate_count'],6)
            self.assertEqual(result['vector_counts']['full'],32)
            self.assertIn('README.md',[f.name for f in Path(result['workspace']).iterdir()])

if __name__=='__main__':unittest.main()

class MoreTechnologyTests(unittest.TestCase):
    def test_repeater_in_export_with_standard_buffer(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); lib=std_library(p/'std.spice')
            gates=[{'id':f'z{i}','type':'AndGate','inputs':['A',f'B{i}']} for i in range(9)]
            cv=p/'buffered.cv'
            ir_to_cv({'name':'buffered','inputs':['A']+[f'B{i}' for i in range(9)],
                      'gates':gates,'outputs':{f'Y{i}':f'z{i}' for i in range(9)}},cv)
            cfg={'reference':{'type':'netlist'},'project_name':'BufferedStd',
                 'standard_cell_libraries':[str(lib)],
                 'repeaters':{'enabled':True,'max_fanout':3},
                 'gate_implementations':{'Buffer':{'source':'standard','cell':'test_buf','inputs':['A'],'output':'X'}}}
            result=build_project(cv,[CELLS],p/'out',cfg)
            self.assertGreater(result['repeater_count'],0)
            wr=Path(result['workspace'])
            self.assertTrue((wr/'sch/STD_test_buf.sym').is_file())
            content=(wr/'sch/BufferedStd_custom.sch').read_text()
            self.assertIn('STD_test_buf.sym',content)
            report=json.loads((wr/'docs/buffer_report.json').read_text())
            self.assertEqual(report['inserted'],result['repeater_count'])
            self.assertIn('not',report['method'].lower())

    def test_gf180_standard_port_mappings(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);cv=mini_cv(p/'and.cv')
            lib=p/'gf180.spice'
            lib.write_text('.subckt gf180mcu_fd_sc_mcu7t5v0__and2_1 A B Z VDD VSS VNW VPW\n.ends\n')
            config={'process':{'id':'gf180mcuD'},'reference':{'type':'expressions','outputs':{'Y':'A & B'}},
                    'standard_cell_libraries':[str(lib)],
                    'gate_implementations':{'AndGate':{'source':'standard','cell':'gf180mcu_fd_sc_mcu7t5v0__and2_1',
                                                     'inputs':['A','B'],'output':'Z'}}}
            result=build_project(cv,[],p/'out',config)
            wr=Path(result['workspace'])
            self.assertIn('5 V',(wr/'README.md').read_text())
            self.assertIn('VSS', (wr/'sch/STD_gf180mcu_fd_sc_mcu7t5v0__and2_1.sym').read_text())
            self.assertIn('VSS', (wr/'docs/cell_mapping.json').read_text())

    def test_bad_std_pin_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);cv=mini_cv(p/'and.cv');lib=std_library(p/'std.spice')
            cfg={'reference':{'type':'netlist'},'standard_cell_libraries':[str(lib)],
                 'gate_implementations':{'AndGate':{'source':'standard','cell':'test_and2',
                                    'inputs':['A','WRONG'],'output':'Z'}}}
            with self.assertRaisesRegex(CircuitError,'not in .subckt ports'):
                build_project(cv,[],p/'out',cfg)
