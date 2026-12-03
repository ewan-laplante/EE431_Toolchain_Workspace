"""Hierarchy, Liberty/LEF and exported-schematic regression tests."""
import copy, itertools, json, tempfile, unittest
from pathlib import Path

from logicforge.ai_cv import ir_to_cv
from logicforge.builder import build_project
from logicforge.circuit import CircuitError, parse_cv
from logicforge.equivalence import prove_exported_schematic, prove_exported_hierarchy
from logicforge.libraries import parse_liberty,parse_lef,insert_timing_repeaters
from logicforge.hierarchy import select_top_scope

ROOT=Path(__file__).resolve().parent.parent
CELLS=ROOT/'examples/cells'


def library_files(root):
    lib=root/'synthetic.lib'
    # A deliberately tiny Liberty fixture (not a characterized foundry lib).
    lib.write_text('''library(synth) {
  time_unit : "1ns";
  capacitive_load_unit(1, pf);
  lu_table_template(delay) { variable_1 : input_net_transition; variable_2 : total_output_net_capacitance;
    index_1("0.01, 0.20"); index_2("0.01, 0.08"); }
  cell(test_and) {
    pin(A) { direction : input; capacitance : 0.012; }
    pin(B) { direction : input; capacitance : 0.012; }
    pin(Y) { direction : output; max_capacitance : 0.045;
      timing() { related_pin : "A";
        cell_rise(delay) { values("0.06, 0.60", "0.08, 0.63"); }
        cell_fall(delay) { values("0.06, 0.60", "0.08, 0.63"); }
      }
    }
  }
  cell(test_buffer) {
    pin(A) { direction : input; capacitance : 0.009; }
    pin(Y) { direction : output; max_capacitance : 0.1;
      timing() { related_pin : "A";
        cell_rise(delay) { values("0.01, 0.06", "0.03, 0.08"); }
        cell_fall(delay) { values("0.01, 0.06", "0.03, 0.08"); }
      }
    }
  }
}''')
    lef=root/'synthetic.lef'
    lef.write_text('''VERSION 5.8 ;
MACRO test_and
  CLASS CORE ;
  SIZE 1.4 BY 2.7 ;
  PIN A
    DIRECTION INPUT ;
  END A
  PIN Y
    DIRECTION OUTPUT ;
  END Y
END test_and
MACRO test_buffer
  SIZE 1.1 BY 2.7 ;
  PIN Y
    DIRECTION OUTPUT ;
  END Y
END test_buffer''')
    spice=root/'synthetic.spice'
    spice.write_text('''* fixture only, no transistor definition
.subckt test_and A B Y VPWR VGND VPB VNB
.ends test_and
.subckt test_buffer A Y VPWR VGND VPB VNB
.ends test_buffer
''')
    return lib,lef,spice


class AdvancedTests(unittest.TestCase):
    def test_hierarchy_export_and_focus_selection(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            original=json.loads((ROOT/'examples/cv/hierarchical_xor.cv').read_text())
            original['focussedCircuit']='child_xor'
            q=p/'nested.cv';q.write_text(json.dumps(original))
            c=parse_cv(q)
            self.assertEqual(c.input_pins,['P','Q'])
            self.assertEqual(c.hierarchy['main'],'top')
            for a,b in itertools.product((0,1),repeat=2):
                self.assertEqual(c.evaluate({'P':a,'Q':b}),{'R':a^b})
            result=build_project(q,[CELLS],p/'out',{'project_name':'Nested','reference':{'type':'expressions','outputs':{'R':'P^Q'}}})
            sch=Path(result['workspace'])/'sch/Nested_custom.sch'
            self.assertIn('LF_scope_child_xor.sym',sch.read_text())
            self.assertEqual(result['formal_equivalence']['status'],'PASS')
            self.assertEqual(result['hierarchy_scopes'],2)
            self.assertIn('child_instances_read', str(result['formal_equivalence']))

    def test_proof_fails_when_exported_wire_changes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=ROOT/'examples/cv/generated_xor.cv'
            result=build_project(src,[CELLS],p/'out',{'project_name':'Proof','reference':{'type':'expressions','outputs':{'Y':'A^B'}}})
            wr=Path(result['workspace']);sch=wr/'sch/Proof_custom.sch'
            self.assertEqual(result['formal_equivalence']['status'],'PASS')
            # Both connected endpoints are changed to an undriven label.
            text=sch.read_text().replace('lab=Y}', 'lab=BAD}', 1)
            sch.write_text(text)
            from logicforge.xschem_primitives import extract_pins
            from logicforge.builder import discover_cells,normalize_cells,get_parts
            c=parse_cv(src);parts,_=get_parts(c,{})
            pinmaps=normalize_cells(discover_cells([CELLS]),{'XorGate'},{},wr/'sch', {'id':'sky130A'})
            proof=prove_exported_schematic(c,sch,parts,{'XorGate':'XOR'},pinmaps)
            self.assertEqual(proof['status'],'FAIL')

    def test_characterized_liberty_lef_and_buffering(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);lib,lef,spice=library_files(p)
            parsed=parse_liberty([lib]);self.assertIn('test_and',parsed['cells']);self.assertAlmostEqual(parsed['cells']['test_buffer']['pins']['A']['capacitance_pf'],.009)
            self.assertAlmostEqual(parse_lef([lef])['test_and']['size_um'][1],2.7)
            ir={'name':'fanouts','inputs':['A','C']+[f'B{i}' for i in range(10)],
                'gates':[{'id':'root','type':'AndGate','inputs':['A','C']}]+[{'id':f'z{i}','type':'AndGate','inputs':['root',f'B{i}']} for i in range(10)],
                'outputs':{f'Y{i}':f'z{i}' for i in range(10)}}
            cv=p/'fanouts.cv';ir_to_cv(ir,cv)
            cfg={'project_name':'Timing', 'reference':{'type':'netlist'},
                 'standard_cell_libraries':[str(spice)],'liberty_libraries':[str(lib)],'lef_libraries':[str(lef)],
                 'gate_implementations':{
                   'AndGate':{'source':'standard','cell':'test_and','inputs':['A','B'],'output':'Y'},
                   'Buffer':{'source':'standard','cell':'test_buffer','inputs':['A'],'output':'Y'}},
                 'repeaters':{'enabled':True,'strategy':'timing','max_fanout':4,'min_gain_ns':0.01}}
            result=build_project(cv,[],p/'out',cfg)
            self.assertGreater(result['repeater_count'],0)
            self.assertEqual(result['formal_equivalence']['status'],'PASS')
            wr=Path(result['workspace'])
            report=json.loads((wr/'docs/buffer_report.json').read_text())
            self.assertTrue(all(row['method']=='Liberty delay-guided' for row in report['branches']))
            self.assertIn('test_buffer',(wr/'docs/liberty_catalog.json').read_text())
            self.assertTrue((wr/'docs/logic_analysis.svg').exists())
            self.assertIn('timing',(wr/'README.md').read_text().lower())

    def test_timing_buffer_requires_characterization(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);cv=p/'and.cv'
            ir_to_cv({'name':'and','inputs':['A','B'],'gates':[{'id':'G','type':'AndGate','inputs':['A','B']}],'outputs':{'Y':'G'}},cv)
            lib,lef,spice=library_files(p)
            cfg={'reference':{'type':'expressions','outputs':{'Y':'A & B'}},
                 'standard_cell_libraries':[str(spice)],
                 'gate_implementations':{'AndGate':{'source':'standard','cell':'test_and','inputs':['A','B'],'output':'Y'},
                                         'Buffer':{'source':'standard','cell':'test_buffer','inputs':['A'],'output':'Y'}},
                 'repeaters':{'enabled':True,'strategy':'timing'}}
            with self.assertRaisesRegex(CircuitError,'Liberty'):
                build_project(cv,[CELLS],p/'out',cfg)

    def test_bdd_proof_not_a_gate_count_check(self):
        from logicforge.equivalence import prove_parts
        c=parse_cv(ROOT/'examples/cv/generated_xor.cv')
        actual=c.gates[0]
        result=prove_parts(c,[('AndGate',list(actual.inputs),actual.output)])
        self.assertEqual(result['status'],'FAIL')

if __name__=='__main__':unittest.main()

class AdditionalCoverage(unittest.TestCase):
    def test_three_level_hierarchy_and_child_modification(self):
        from logicforge.equivalence import prove_exported_hierarchy
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            data=json.loads((ROOT/'examples/cv/hierarchical_xor.cv').read_text())
            top,child=data['scopes']
            middle=copy.deepcopy(top)
            middle['id']='middle';middle['name']='Middle'
            top['SubCircuit'][0]['customData']['id']='middle'
            data['scopes']=[top,middle,child]
            q=p/'three.cv';q.write_text(json.dumps(data))
            c=parse_cv(q)
            result=build_project(q,[CELLS],p/'out',{'project_name':'Three','reference':{'type':'expressions','outputs':{'R':'P ^ Q'}}})
            self.assertEqual(result['hierarchy_scopes'],3)
            self.assertEqual(result['formal_equivalence']['status'],'PASS')
            self.assertEqual(result['formal_equivalence']['exported_schematic']['child_instances_read'],2)

    def test_custom_buffer_pair_can_be_selected_with_liberty(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);lib,lef,spice=library_files(p)
            # A simple hierarchical double inverter used only to check the
            # custom-cell packaging and pin-mapping path; not SPICE-simulated.
            cell_dir=p/'my_cells';cell_dir.mkdir()
            (cell_dir/'BUF.sym').write_bytes((CELLS/'Inverter.sym').read_bytes())
            (cell_dir/'Inverter.sym').write_bytes((CELLS/'Inverter.sym').read_bytes())
            (cell_dir/'Inverter.sch').write_bytes((CELLS/'Inverter.sch').read_bytes())
            (cell_dir/'BUF.sch').write_text('''v {xschem version=3.4.4 file_version=1.2}
G {}\nK {}\nV {}\nS {}\nE {}
C {Inverter.sym} 200 200 0 0 {name=xinv1}
C {Inverter.sym} 450 200 0 0 {name=xinv2}
N 140 200 80 200 {lab=A}
N 270 200 390 200 {lab=MID}
N 520 200 580 200 {lab=Y}
N 190 160 190 100 {lab=VDD}
N 440 160 440 100 {lab=VDD}
N 210 230 210 300 {lab=GND}
N 460 230 460 300 {lab=GND}
C {devices/ipin.sym} 80 200 0 0 {name=IN lab=A}
C {devices/opin.sym} 580 200 0 0 {name=OUT lab=Y}
C {devices/iopin.sym} 190 100 0 0 {name=PWR lab=VDD}
C {devices/iopin.sym} 210 300 0 0 {name=GND lab=GND}
''')
            lib.write_text(lib.read_text().replace('test_buffer','BUF'))
            ir={'name':'fanouts','inputs':['A','C']+[f'B{i}' for i in range(8)],
                'gates':[{'id':'root','type':'AndGate','inputs':['A','C']}]+
                        [{'id':f'z{i}','type':'AndGate','inputs':['root',f'B{i}']} for i in range(8)],
                'outputs':{f'Y{i}':f'z{i}' for i in range(8)}}
            cv=p/'fanouts.cv';ir_to_cv(ir,cv)
            cfg={'project_name':'HybridBuffer','reference':{'type':'netlist'},
                 'standard_cell_libraries':[str(spice)],'liberty_libraries':[str(lib)],
                 'gate_implementations':{
                    'AndGate':{'source':'standard','cell':'test_and','inputs':['A','B'],'output':'Y'},
                    'Buffer':{'source':'custom','cell':'BUF','pins':{'inputs':['A'],'output':'Y','vdd':'VDD','gnd':'GND'}}},
                 'repeaters':{'enabled':True,'strategy':'timing','max_fanout':3,'min_gain_ns':0.01}}
            result=build_project(cv,[cell_dir],p/'out',cfg)
            self.assertGreater(result['repeater_count'],0)
            wr=Path(result['workspace'])
            self.assertTrue((wr/'sch/BUF.sch').is_file())
            self.assertTrue((wr/'sch/Inverter.sch').is_file())
            self.assertEqual(result['formal_equivalence']['status'],'PASS')
