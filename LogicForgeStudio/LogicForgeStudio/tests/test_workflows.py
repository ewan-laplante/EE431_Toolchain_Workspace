"""Independent stage/reuse/compare tests; no electrical claims without ngspice."""
import csv,json,re,tempfile,unittest
from pathlib import Path
from logicforge.builder import build_project
from logicforge.circuit import CircuitError
from logicforge.workflows import (verify_cv,verify_existing,verify_waveform_csv,
  add_testbench,analyze_existing,compare_variants,package_existing,prove_existing_schematic)

ROOT=Path(__file__).resolve().parent.parent
CV=next((ROOT/'examples/cv').glob('4_bit*'))
CELLS=ROOT/'examples/cells'
CFG={'project_name':'workflow_test','reference':{'type':'preset','name':'adder'}}

class WorkflowTests(unittest.TestCase):
    def setUp(self):self.t=tempfile.TemporaryDirectory();self.tmp=Path(self.t.name)
    def tearDown(self):self.t.cleanup()
    def test_cv_reference_only(self):
        x=verify_cv(CV,CFG,'full');self.assertEqual(x['cases'],256);self.assertTrue(x['independent']);self.assertEqual(x['status'],'PASS')
    def test_cv_no_reference_not_independent(self):
        x=verify_cv(CV,{},'quick');self.assertFalse(x['independent'])
    def test_steps_skipped_without_fake_pass(self):
        cfg={**CFG,'steps':{'testbench':False,'reference_check':False,'formal_equivalence':False,'package':False}}
        built=build_project(CV,[CELLS],self.tmp,cfg)
        self.assertIsNone(built['zip']);self.assertEqual(built['formal_equivalence']['status'],'NOT_RUN')
        self.assertEqual(built['vector_counts'],{})
        ws=Path(built['workspace'])
        self.assertEqual(json.loads((ws/'docs/sim_modes.json').read_text()),{})
        self.assertIn('Steps deliberately skipped',(ws/'README.md').read_text())
    def test_add_tb_to_existing_schematic_no_rebuild(self):
        cfg={**CFG,'steps':{'testbench':False}}
        built=build_project(CV,[CELLS],self.tmp,cfg,zip_project=False)
        ws=Path(built['workspace']);schematic=ws/'sch/workflow_test_custom.sch';before=schematic.read_bytes()
        result=add_testbench(ws,CV,CFG,mode='quick',module='workflow_test_custom')
        self.assertEqual(result['status'],'PASS');self.assertEqual(schematic.read_bytes(),before)
        self.assertTrue((ws/'scripts/verify_workspace.py').exists())
        self.assertEqual(verify_existing(ws)['status'],'PASS')
        with self.assertRaises(CircuitError):add_testbench(ws,CV,CFG,mode='quick',module='workflow_test_custom')
    def test_existing_reproof_detects_changed_wire(self):
        built=build_project(CV,[CELLS],self.tmp,CFG,zip_project=False);ws=Path(built['workspace'])
        self.assertEqual(prove_existing_schematic(ws)['status'],'PASS')
        schematic=ws/'sch/workflow_test_custom.sch'
        raw=schematic.read_text()
        matches=list(re.finditer(r'N ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+) \{lab=([^} ]+)\}',raw))
        self.assertTrue(matches)
        # Force incorrect logic by swapping one named source stub to a different input.
        replacement=next((m for m in matches if m.group(5) in ('A0','B0','A1','B1')),None)
        self.assertIsNotNone(replacement)
        original=replacement.group(5);other='B0' if original!='B0' else 'A0'
        raw=raw[:replacement.start(5)]+other+raw[replacement.end(5):]
        schematic.write_text(raw)
        try:
            proof=prove_existing_schematic(ws)
            self.assertEqual(proof['status'],'FAIL')
        except CircuitError:
            pass
    def test_verify_manual_waveform(self):
        expected=self.tmp/'vectors.csv';wave=self.tmp/'out.dat'
        with expected.open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['case','A','Y']);w.writerow([0,0,1]);w.writerow([1,1,0])
        # wrdata rows at times 0, .05, .08, .10, .16, .20 microseconds
        wave.write_text('\n'.join(f'{time*1e-9:.12g} {a} {y}' for time,a,y in
            [(0,0,1.8),(50,0,1.8),(80,0,1.8),(100,1.8,0),(150,1.8,0),(180,1.8,0),(210,1.8,0)])+'\n')
        self.assertEqual(verify_waveform_csv(expected,wave)['status'],'PASS')
        expected.write_text(expected.read_text().replace('1,1,0','1,1,1'))
        self.assertEqual(verify_waveform_csv(expected,wave)['status'],'FAIL')
    def test_missing_waveform_fails(self):
        built=build_project(CV,[CELLS],self.tmp,CFG,zip_project=False)
        with self.assertRaises(CircuitError):verify_existing(built['workspace'],mode='quick')
    def test_analyze_existing_and_package(self):
        built=build_project(CV,[CELLS],self.tmp,CFG,zip_project=False)
        self.assertEqual(analyze_existing(built['workspace'])['status'],'PASS')
        self.assertTrue(Path(package_existing(built['workspace'])['zip']).exists())
    def test_comparison_profiles(self):
        res=compare_variants(CV,[CELLS],self.tmp,CFG,[
          {'name':'baseline','overrides':{'repeaters':{'enabled':False}}},
          {'name':'buffered','overrides':{'repeaters':{'enabled':True,'strategy':'fanout','max_fanout':4}}}])
        self.assertEqual(res['status'],'PASS');self.assertEqual(len(res['variants']),2)
        self.assertTrue(Path(res['zip']).is_file())
        self.assertTrue((Path(res['comparison_folder'])/'comparison.csv').is_file())

if __name__=='__main__':unittest.main()

class StageRunnerTests(unittest.TestCase):
    def test_verify_only_stage_without_ngspice_or_xschem(self):
        import time
        from logicforge.jobs import start, status
        with tempfile.TemporaryDirectory() as t:
            from logicforge.builder import build_project
            root=Path(t)
            built=build_project(CV,[CELLS],root,CFG,zip_project=False)
            ws=Path(built['workspace'])
            meta=json.loads((ws/'docs/sim_modes.json').read_text())['quick']
            with (ws/'docs'/meta['vector_file']).open() as csvfile:
                rows=list(csv.DictReader(csvfile))
            columns=meta['inputs']+meta['outputs'];vdd=meta['vdd']
            with (ws/'simulation_results'/meta['waveform']).open('w') as f:
                for i,row in enumerate(rows):
                    # Samples at 50%, 80%, 90% of a period, enough to interpolate at 65%.
                    for frac in (.1,.5,.8,.9):
                        values=[float(row[n])*vdd for n in columns]
                        tsec=(i+frac)*meta['period_ns']*1e-9
                        f.write(' '.join(map(str,[tsec]+values))+'\n')
            job=start(ws,'quick','verify')
            for _ in range(50):
                result=status(job['job_id'])
                if result['status']!='RUNNING':break
                time.sleep(.05)
            self.assertEqual(result['status'],'PASS',result['log_tail'])
            self.assertIn('PASS:',result['log_tail'])
