import csv
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import route_batch as rr
import spice_check as sc
from layout_data import read_layout


class IncrementalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.placements,cls.nets,cls.order=rr.validate_source(ROOT/'input')

    def test_real_gate_and_netlist_match(self):
        self.assertEqual(len(self.rows),22)
        self.assertEqual(len(self.placements),22)
        self.assertEqual(len(self.order),17)
        self.assertEqual(self.order[0],'G0')
        self.assertEqual({(t.inst,t.pin) for t in self.nets['G0']},
                         {('G0','Y'),('P1_and_G0','B'),('S1','B')})

    def test_all_physical_points_have_layers(self):
        for name in self.order:
            for t in self.nets[name]:
                self.assertIn(t.layer,('poly','locali','metal1'))
                self.assertLess(abs(t.x),1000000)
                self.assertLess(abs(t.y),1000000)

    def test_first_candidate_matches_proven_G0_approach(self):
        options=rr.trunk_options(self.nets['G0'])
        first=next(options)
        self.assertEqual(first,rr.CandidateSettings(9500,0))
        code,shape=rr.paint_route('G0',self.nets['G0'],first)
        for layer in ('polycont','viali','via1','via2','metal1','metal2','metal3'):
            self.assertIn('paint '+layer,code)
            self.assertIn(layer,shape)
        self.assertIn('save Sklansky_4bit_Candidate',code)
        self.assertEqual(len(shape['via1']),3)
        self.assertEqual(len(shape['via2']),3)

    def test_branch_shift_actually_changes_geometry(self):
        a,b=self.nets['G0'],rr.CandidateSettings(9500,300)
        _,shapes=rr.paint_route('G0',a,b)
        self.assertEqual(len(shapes['metal2']),4*len(a))
        self.assertIn('via2',shapes)

    def test_static_collision_with_other_net(self):
        _,shapes=rr.paint_route('G0',self.nets['G0'],rr.CandidateSettings(9500))
        old={'metal2':[shapes['metal2'][0]]}
        self.assertIn('metal2',rr.statically_blocked(shapes,old))
        self.assertIsNone(rr.statically_blocked(shapes,{}))
        self.assertFalse(rr.nearby((0,0,10,10),(100,100,200,200)))

    def toy_deck(self, connected=(), short=False, missing=False):
        lines=['.subckt AND A B VDD Y GND','.ends AND',
               '.subckt XOR A B Y','.ends XOR',
               '.subckt OR A B VDD Y GND','.ends OR']
        for row in self.rows:
            inst=row['magic_instance']
            cell=row['cell']
            ports=['A','B','Y'] if cell=='XOR' else ['A','B','VDD','Y','GND']
            pins=[]
            for p in ports:
                logical={'A':row['input_a'],'B':row['input_b'],'Y':row['logic_output']}.get(p,p)
                node=f'{inst}_{p}'
                if logical in connected:
                    node=f'connected_{logical}'
                if short and logical=='G1':
                    node='connected_G0'
                pins.append(node)
            if missing and inst=='S1':
                continue
            lines.append('X'+inst+' '+' '.join(pins)+' '+cell)
        return '\n'.join(lines)+'\n'

    def test_spice_baseline_and_connected_G0(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'toy.spice'
            p.write_text(self.toy_deck())
            self.assertTrue(sc.check(p,self.rows,[])['passed'])
            self.assertFalse(sc.check(p,self.rows,['G0'])['passed'])
            p.write_text(self.toy_deck(['G0']))
            report=sc.check(p,self.rows,['G0'])
            self.assertTrue(report['passed'],report)
            self.assertEqual(report['connected_nodes']['g0'],'connected_g0')

    def test_spice_short_catches_unintended_net_merge(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'toy.spice'
            p.write_text(self.toy_deck(['G0'],short=True))
            report=sc.check(p,self.rows,['G0'])
            self.assertFalse(report['passed'])
            self.assertTrue(report['shorts'])

    def test_spice_missing_gate_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'toy.spice'
            p.write_text(self.toy_deck(['G0'],missing=True))
            report=sc.check(p,self.rows,['G0'])
            self.assertFalse(report['passed'])
            self.assertIn('missing extracted pin',str(report['missing']).lower())

    def test_spice_continuation_lines_supported(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'toy.spice'
            text=self.toy_deck(['G0'])
            text=text.replace('XG0 G0_A G0_B G0_VDD connected_G0 G0_GND AND',
                              'XG0 G0_A G0_B G0_VDD\n+ connected_G0 G0_GND AND')
            p.write_text(text)
            self.assertTrue(sc.check(p,self.rows,['G0'])['passed'])

    def test_prepare_no_source_mutation_and_precise_plan(self):
        with tempfile.TemporaryDirectory() as td:
            sample=ROOT/'input'/'XOR.mag'
            digest_before=rr.digest(sample)
            out=Path(td)/'runs'
            self.assertEqual(rr.main(['--prepare','--output',str(out)]),0)
            run=next(out.iterdir())
            self.assertTrue((run/'preview_G0.tcl').is_file())
            self.assertEqual(rr.digest(sample),digest_before)
            import json
            report=json.loads((run/'progress.json').read_text())
            self.assertFalse(report['power_routed'])
            self.assertEqual(report['placement_instances'],22)
            self.assertEqual(report['internally_driven_nets'],17)

    def test_seed_requires_same_22_placements(self):
        with tempfile.TemporaryDirectory() as td:
            from argparse import Namespace
            args=Namespace(resume=None,seed_g0=ROOT/'input'/('Sklansky_4bit_Placed.mag'),
                           output=Path(td))
            run,report=rr.prepare_workspace(args,ROOT/'input',self.rows,self.nets,self.order)
            self.assertTrue(report['seed_g0_requires_fresh_validation'])
            self.assertTrue((run/'Sklansky_4bit_Routed.mag').is_file())

    def test_accept_then_rollback_on_short(self):
        with tempfile.TemporaryDirectory() as td:
            td=Path(td)
            for n in rr.INPUT_FILES:
                shutil.copy2(ROOT/'input'/n,td/n)
            shutil.copy2(ROOT/'input'/('Sklansky_4bit_Placed.mag'),td/'Sklansky_4bit_Routed.mag')
            (td/'attempt_logs').mkdir();(td/'checkpoints').mkdir()
            original=(td/'Sklansky_4bit_Routed.mag').read_bytes()
            from argparse import Namespace
            args=Namespace(max_candidates=1,timeout=1)
            progress={'candidate_cursor':{}}
            def fake_magic(work,tcl,log,magic,rc,timeout):
                log.write_text('fake magic success')
                # Synthetic trial file with more metal2/3, unlike original.
                path=work/'Sklansky_4bit_Candidate.mag'
                path.write_text((work/'Sklansky_4bit_Routed.mag').read_text()
                     +'<< metal2 >>\nrect 100 100 300 300\n'
                     +'<< metal3 >>\nrect 100 100 300 300\n')
                return 0
            def fake_audit(work,cell,prefix,magic,rc,timeout):
                f=work/(prefix+'.spice')
                f.write_text(self.toy_deck(['G0']))
                return {'magic_return_code':0,'drc_errors':0,'extraction_completed':True}
            with patch.object(rr,'run_magic',fake_magic), patch.object(rr,'audit_magic',fake_audit):
                success=rr.route_one_net(td,'G0',self.nets['G0'],[],self.rows,
                                         'fake',td/'fake.rc',args,progress)
            self.assertIn('checkpoint',success)
            self.assertNotEqual((td/'Sklansky_4bit_Routed.mag').read_bytes(),original)
            assert (td/'checkpoints'/'after_01_G0.mag').exists()

            # Reject a new net if extracted SPICE does not show intended route.
            before=(td/'Sklansky_4bit_Routed.mag').read_bytes()
            def failing_audit(work,cell,prefix,magic,rc,timeout):
                (work/(prefix+'.spice')).write_text(self.toy_deck(['G0']))
                return {'magic_return_code':0,'drc_errors':0,'extraction_completed':True}
            with patch.object(rr,'run_magic',fake_magic),patch.object(rr,'audit_magic',failing_audit):
                rejected=rr.route_one_net(td,'S0',self.nets['S0'],['G0'],self.rows,
                                          'fake',td/'fake.rc',args,progress)
            self.assertEqual(rejected['status'],'UNROUTED')
            self.assertEqual((td/'Sklansky_4bit_Routed.mag').read_bytes(),before)


if __name__=='__main__': unittest.main()
