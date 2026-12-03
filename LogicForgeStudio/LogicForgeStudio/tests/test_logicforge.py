import json, csv, tempfile, unittest
from pathlib import Path
from logicforge.circuit import CircuitError, parse_cv, infer_buses
from logicforge.builder import build_project, discover_cells
from logicforge.reference import safe_expr, generate_vectors
from logicforge.ai_cv import ir_to_cv

ROOT=Path(__file__).resolve().parent.parent
CELLS=ROOT/'examples/cells'
CV=ROOT/'examples/cv'


class LogicForgeTests(unittest.TestCase):
    def test_parsing_legacy_circuitverse(self):
        expected={'4_bit':(22,8),'8_bit':(32,10),'16_bit':(75,17)}
        for prefix,(gates,pins) in expected.items():
            with self.subTest(prefix=prefix):
                c=parse_cv(next(CV.glob(prefix+'*.cv')))
                self.assertEqual(len(c.gates),gates)
                self.assertEqual(len(c.inputs),pins)

    def test_nonadder_ir_roundtrip_and_expression(self):
        ir={'name':'XOR comparison','inputs':['A','B'],
            'gates':[{'id':'x0','type':'XorGate','inputs':['A','B']}],
            'outputs':{'Y':'x0'}}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.cv'
            result=ir_to_cv(ir,p)
            self.assertEqual(result['gates'],1)
            c=parse_cv(p)
            self.assertEqual(c.evaluate({'A':0,'B':0}),{'Y':0})
            self.assertEqual(c.evaluate({'A':1,'B':0}),{'Y':1})
            project=build_project(p,[CELLS],Path(d)/'out',
                                  {'project_name':'XOR_Logic','reference':{'type':'expressions','outputs':{'Y':'A ^ B'}},
                                   'testbench':{'quick_vectors':4,'full_max_input_bits':2}})
            root=Path(project['workspace'])
            self.assertTrue((root/'sch/XOR_Logic_custom.sch').is_file())
            self.assertTrue((root/'sch/XOR_Logic_custom.sym').is_file())
            self.assertTrue((root/'sch/XOR_Logic_custom_tb_full.sch').is_file())
            self.assertTrue((root/'scripts/verify_waveforms.py').is_file())
            self.assertEqual(project['vector_counts']['full'],4)
            self.assertTrue(Path(project['zip']).is_file())

    def test_bad_reference_blocks_workspace(self):
        ir={'name':'XOR','inputs':['A','B'],
            'gates':[{'id':'n','type':'XorGate','inputs':['A','B']}],
            'outputs':{'Y':'n'}}
        with tempfile.TemporaryDirectory() as d:
            cv=Path(d)/'xor.cv';ir_to_cv(ir,cv)
            with self.assertRaisesRegex(CircuitError,'fails reference'):
                build_project(cv,[CELLS],Path(d)/'out',
                              {'project_name':'Wrong','reference':{'type':'expressions','outputs':{'Y':'A & B'}}})

    def test_recursive_discovery_and_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for stem in ('AND','OR','XOR','NAND','NOR','Inverter'):
                part=root/'nested'/stem;part.mkdir(parents=True)
                for ext in ('.sch','.sym'):(part/(stem+ext)).write_bytes((CELLS/(stem+ext)).read_bytes())
            found=discover_cells([root])
            self.assertIn('XOR',found);self.assertEqual(len(found),6)
            collision=root/'another';collision.mkdir()
            for ext in ('.sch','.sym'):(collision/('XOR'+ext)).write_bytes((CELLS/('XOR'+ext)).read_bytes())
            with self.assertRaisesRegex(CircuitError,'duplicate'):
                discover_cells([root])

    def test_reference_expression_security(self):
        self.assertEqual(safe_expr('(A+B+Cin) >> 4',{'A':15,'B':1,'Cin':0}),1)
        self.assertEqual(safe_expr('(A & 3) if Sel else B',{'A':7,'B':2,'Sel':1}),3)
        for expression in ("__import__('os').system('echo NO')",'(4).real','A**B','A[0]'):
            with self.subTest(expr=expression):
                with self.assertRaises(CircuitError):safe_expr(expression,{'A':1,'B':2})

    def test_legacy_adder_preset(self):
        with tempfile.TemporaryDirectory() as d:
            for prefix in ('4_bit','8_bit','16_bit'):
                with self.subTest(prefix=prefix):
                    r=build_project(next(CV.glob(prefix+'*.cv')),[CELLS],Path(d),
                      {'project_name':'Case_'+prefix,'reference':{'type':'preset','name':'adder'},
                       'testbench':{'quick_vectors':20,'full_max_input_bits':10}})
                    self.assertTrue(r['independently_verified'])
                    self.assertGreater(r['gate_count'],0)

    def test_auto_bus_width(self):
        c=parse_cv(next(CV.glob('16_bit*.cv')))
        bus=infer_buses(c.input_pins)
        self.assertEqual([n for _,n in bus['A']],['A'+str(i) for i in range(8,16)])
        self.assertIn('G7_0',bus)

    def test_ir_invalid_gate_does_not_write(self):
        bad={'name':'bad','inputs':['A'],'gates':[{'id':'g','type':'NotGate','inputs':['unknown']}],
             'outputs':{'Y':'g'}}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.cv'
            with self.assertRaises(CircuitError):ir_to_cv(bad,p)
            self.assertFalse(p.exists())


if __name__=='__main__':unittest.main()

# Extra regression coverage for arbitrary combinational networks and external references.
class GenericLogicTests(unittest.TestCase):
    def test_n_input_nand_lowering_and_xnor_fallback(self):
        from logicforge.ai_cv import ir_to_cv
        from logicforge.builder import build_project
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            design={'name':'NAND3','inputs':['A0','A1','A2'],
                    'gates':[{'id':'g','type':'NandGate','inputs':['A0','A1','A2']}],
                    'outputs':{'Y':'g'}}
            cv=root/'nand.cv';ir_to_cv(design,cv)
            result=build_project(cv,[CELLS],root/'out',
                {'project_name':'Nand3','reference':{'type':'expressions','outputs':{'Y':'~(A0 & A1 & A2)'}},
                 'testbench':{'full_max_input_bits':3}})
            self.assertEqual(result['lowered_instances'],3)
            self.assertEqual(result['vector_counts']['full'],8)
            design={'name':'XNOR2','inputs':['A','B'],
                    'gates':[{'id':'g','type':'XnorGate','inputs':['A','B']}],
                    'outputs':{'Y':'g'}}
            cv=root/'xnor.cv';ir_to_cv(design,cv)
            result=build_project(cv,[CELLS],root/'out',
                {'project_name':'Xnor2','reference':{'type':'expressions','outputs':{'Y':'~(A ^ B)'}},
                 'testbench':{'full_max_input_bits':2}})
            self.assertEqual(result['lowered_instances'],2)

    def test_truth_table_reference(self):
        from logicforge.ai_cv import ir_to_cv
        from logicforge.builder import build_project
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            ir={'name':'AND','inputs':['A','B'],'gates':[{'id':'g','type':'AndGate','inputs':['A','B']}],
                'outputs':{'Y':'g'}}
            cv=root/'and.cv';ir_to_cv(ir,cv)
            (root/'truth.csv').write_text('A,B,Y\n0,0,0\n0,1,0\n1,0,0\n1,1,1\n')
            result=build_project(cv,[CELLS],root/'out',
                {'project_name':'AndTable','reference':{'type':'truth_table','file':'truth.csv'},
                 'testbench':{'full_max_input_bits':2}})
            self.assertEqual(result['vector_counts']['full'],4)

    def test_generic_waveform_checker_synthetic(self):
        import importlib.util
        from logicforge.ai_cv import ir_to_cv
        from logicforge.builder import build_project
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            ir={'name':'XOR','inputs':['A','B'],'gates':[{'id':'g','type':'XorGate','inputs':['A','B']}],
                'outputs':{'Y':'g'}}
            cv=root/'xor.cv';ir_to_cv(ir,cv)
            build=build_project(cv,[CELLS],root/'out',
                {'project_name':'WaveformDemo','reference':{'type':'expressions','outputs':{'Y':'A ^ B'}},
                 'testbench':{'quick_vectors':4,'full_max_input_bits':2}})
            dst=Path(build['workspace'])
            with (dst/'docs/quick_vectors.csv').open(newline='') as stream:
                fields=list(csv.DictReader(stream))
            lines=[]
            for i,record in enumerate(fields):
                voltage=['1.8' if record[name]=='1' else '0' for name in ('A','B','Y')]
                for offset in (0.001,0.3,0.999):
                    lines.append(f'{(i+offset)*100e-9:.15g} '+ ' '.join(voltage))
            data=dst/'simulation_results'/'WaveformDemo_custom_quick_transient.dat'
            data.write_text('\n'.join(lines)+'\n')
            spec=importlib.util.spec_from_file_location('lfchecker',dst/'scripts/verify_waveforms.py')
            verifier=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(verifier)
            verifier.ROOT=dst
            verifier.verify('quick',data)
