import csv
import json
from pathlib import Path
from argparse import Namespace
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import route_io as io
from layout_data import read_layout,read_placement,signal_nets


class IOTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=ROOT/'input'
        with (root/'placement_map.csv').open(newline='') as f:
            cls.rows=list(csv.DictReader(f))
        cls.nets=signal_nets(cls.rows,read_placement(root/(io.TOP+'.mag')),
                {n:read_layout(root/(n+'.mag')) for n in io.CELL_NAMES})

    @staticmethod
    def synthetic_spice(rows, connected=(), top=io.CANDIDATE, wrong_gate=None):
        ports=['.subckt XOR A B Y','.ends XOR',
               '.subckt AND A B VDD Y GND','.ends AND',
               '.subckt OR A B VDD Y GND','.ends OR']
        if connected:
            ports.append('.subckt '+top+' '+' '.join(connected))
        for row in rows:
            inst=row['magic_instance'];cell=row['cell']
            pins=['A','B','Y'] if cell=='XOR' else ['A','B','VDD','Y','GND']
            values=[]
            for pin in pins:
                logical={'A':row['input_a'],'B':row['input_b'],'Y':row['logic_output']}.get(pin,pin)
                if logical in io.EXPECTED_INTERNAL or logical in connected:
                    phys=logical.lower()
                else:
                    phys=inst.lower()+'_'+pin.lower()
                if wrong_gate==(inst,pin):phys='broken_node'
                values.append(phys)
            ports.append('X'+inst+' '+' '.join(values)+' '+cell)
        if connected:ports.append('.ends '+top)
        return '\n'.join(ports)+'\n'

    def make_seed(self,p):
        seed=p/'seed';seed.mkdir()
        for f in io.INPUTS:shutil.copy2(ROOT/'input'/f,seed/f)
        shutil.copy2(ROOT/'input'/(io.TOP+'.mag'),seed/'Sklansky_4bit_Routed.mag')
        (seed/'progress.json').write_text(json.dumps({
            'accepted':sorted(io.EXPECTED_INTERNAL),'failed':{},'remaining':[],
            'placement_instances':22}))
        return seed

    def test_real_input_netlist_gates(self):
        self.assertEqual(len(self.rows),22)
        self.assertEqual(len(io.IN_ORDER),8)
        self.assertEqual(len(io.OUT_ORDER),5)
        self.assertEqual({(p.inst,p.pin) for p in self.nets['A0']},
                         {('G0','A'),('S0','A')})
        self.assertEqual({(p.inst,p.pin) for p in self.nets['B3']},
                         {('G3','B'),('P3','B')})

    def test_output_gate_map(self):
        for name,gate in io.OUTPUT_GATE.items():
            matches=[t for t in self.nets[io.LOGIC_OUT[name]]
                     if t.inst==gate and t.pin=='Y']
            self.assertEqual(len(matches),1)

    def test_contact_access_and_top_port_commands(self):
        tcl,shapes,pad=io.paint_candidate('A0',self.nets['A0'],-9000,0,None,1)
        for l in ('polycont','viali','metal1','via1','metal2','via2','metal3'):
            self.assertIn('paint '+l,tcl)
        self.assertEqual(len(shapes['via1']),2)
        self.assertIn('label A0 center metal3',tcl)
        self.assertIn('port A0 make 1 w',tcl)
        self.assertIn('port A0 class input',tcl)
        self.assertIn('port A0 use signal',tcl)
        self.assertLess(pad[0],0)

    def test_output_pad_outside_core(self):
        pts=[t for t in self.nets['G3_0'] if t.inst=='G3_0' and t.pin=='Y']
        x,dy,pady=next(io.io_variations('Cout',pts))
        tcl,shapes,pad=io.paint_candidate('Cout',pts,x,dy,pady,13)
        self.assertGreater(pad[1],80000)
        self.assertIn('port Cout make 13 n',tcl)
        self.assertEqual(len(shapes['via1']),1)

    def test_extracted_connections_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'check.spice'
            p.write_text(self.synthetic_spice(self.rows,['A0','S0']))
            result=io.validate_extraction(p,io.CANDIDATE,self.rows,self.nets,['A0','S0'])
            self.assertTrue(result['passed'],result)

    def test_extracted_connections_detect_bad_port(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'check.spice'
            p.write_text(self.synthetic_spice(self.rows,['A0'],wrong_gate=('S0','A')))
            result=io.validate_extraction(p,io.CANDIDATE,self.rows,self.nets,['A0'])
            self.assertFalse(result['passed'])
            self.assertIn('port_not_connected_to_correct_terminal',str(result))

    def test_missing_top_port_declaration_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'check.spice'
            p.write_text(self.synthetic_spice(self.rows,[]))
            result=io.validate_extraction(p,io.CANDIDATE,self.rows,self.nets,['A0'])
            self.assertFalse(result['passed'])
            self.assertIn('no_top_level_subckt',str(result))

    def test_seed_preparation_does_not_mutate_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp); seed=self.make_seed(tmp)
            orig=io.sha(seed/'Sklansky_4bit_Routed.mag')
            load=io.load_source(seed)
            self.assertEqual(len(load[0]),22)
            self.assertEqual(len(load[1]['A0']),2)
            args=Namespace(resume=None,output=tmp/'out')
            out,progress,rows,nets=io.init_run(seed,args)
            self.assertEqual(io.sha(seed/'Sklansky_4bit_Routed.mag'),orig)
            self.assertEqual(io.sha(out/(io.RUN_TOP+'.mag')),orig)
            self.assertEqual(progress['accepted_ports'],[])
            self.assertTrue((out/'io_progress.json').is_file())

    def test_audit_normalizes_empty_magic_port_check_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp)
            def mock_magic(directory,script,log,exe,rc,timeout):
                self.assertIn('set pc_status [catch {port check} pc_value]',script)
                self.assertIn('elseif {$pc_value eq ""}',script)
                log.write_text('DRC_COUNT: 0\nPORT_CHECK_ERRORS: 0\nEXT_COMPLETE\n')
                (directory/'audit.spice').write_text('* extracted\n')
                return 0
            with patch.object(io,'magic',mock_magic):
                result=io.audit(work,'Sklansky_4bit_IO_Routed','audit','magic',work,10)
            self.assertEqual(result['drc'],0)
            self.assertEqual(result['port_check_errors'],0)
            self.assertTrue(result['extracted'])

    def test_audit_rejects_invalid_port_check_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp)
            def mock_magic(directory,script,log,exe,rc,timeout):
                log.write_text('DRC_COUNT: 0\nPORT_CHECK_ERRORS: -1\nEXT_COMPLETE\n')
                (directory/'audit.spice').write_text('* extracted\n')
                return 0
            with patch.object(io,'magic',mock_magic):
                result=io.audit(work,'Sklansky_4bit_IO_Routed','audit','magic',work,10)
            self.assertEqual(result['port_check_errors'],-1)
            self.assertNotEqual(result['port_check_errors'],0)

    def test_invalid_seed_declined(self):
        with tempfile.TemporaryDirectory() as tmp:
            seed=self.make_seed(Path(tmp))
            p=seed/'progress.json';obj=json.loads(p.read_text());obj['accepted'].remove('G0')
            p.write_text(json.dumps(obj))
            with self.assertRaisesRegex(ValueError,'17-internal-net'):
                io.load_source(seed)

    def test_candidate_rejection_rolls_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);seed=self.make_seed(tmp)
            args=Namespace(resume=None,output=tmp/'out')
            out,status,rows,nets=io.init_run(seed,args)
            original=(out/(io.RUN_TOP+'.mag')).read_bytes()
            calls=[]
            def mock_magic(work,script,log,exe,rc,t):
                calls.append(script)
                (work/(io.CANDIDATE+'.mag')).write_bytes((work/(io.RUN_TOP+'.mag')).read_bytes())
                log.write_text('MOCK ROUTER DID NOT ADD PORT')
                return 0
            with patch.object(io,'magic',mock_magic):
                ret=io.attempt_port(out,'A0',rows,nets,[],status,
                                    Namespace(max_candidates=1,timeout=1),'magic',tmp)
            self.assertFalse(ret['success'])
            self.assertEqual((out/(io.RUN_TOP+'.mag')).read_bytes(),original)
            self.assertEqual(len(calls),1)

if __name__=='__main__':unittest.main()
