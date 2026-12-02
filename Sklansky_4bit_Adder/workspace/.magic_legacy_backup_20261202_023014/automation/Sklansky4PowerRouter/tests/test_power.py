from __future__ import annotations
import csv
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import route_power as p
from layout_data import read_layout,read_placement


class PowerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=ROOT/'input'
        with (cls.root/'placement_map.csv').open(newline='') as f:
            cls.rows=list(csv.DictReader(f))
        cls.pl=read_placement(cls.root/'Sklansky_4bit_Placed.mag')

    def make_accepted(self,tmp):
        source=tmp/'repair';accepted=source/'accepted';accepted.mkdir(parents=True)
        for n in [f'{x}.mag' for x in p.CELLS]+list(p.OTHER):
            shutil.copy2(self.root/n,accepted/n)
        shutil.copy2(self.root/'Sklansky_4bit_Placed.mag',accepted/(p.TOP_SOURCE+'.mag'))
        # For local structural tests, make the precise power-label and contact
        # edits already verified in the user's Docker; do not claim DRC here.
        raw=(accepted/'XOR.mag').read_text()
        raw=raw.replace('rlabel space 3210 2780 3210 2780 7 VDD',
                        'rlabel metal1 1250 2750 1250 2750 7 VDD')
        raw=raw.replace('rlabel space 3120 -1000 3120 -1000 7 GND',
                        'rlabel metal1 1300 -1000 1300 -1000 7 GND')
        raw=raw.replace('<< locali >>','rect 110 490 140 510\n<< locali >>')
        raw=raw.replace('<< metal1 >>','rect 100 475 210 525\n<< metal1 >>')
        (accepted/'XOR.mag').write_text(raw)
        (source/'repair_report.json').write_text(json.dumps({
            'status':'XOR_MASTER_REPAIRED_DRC_AND_EXTRACTION_VERIFIED',
            'selected_candidate':1,
            'accepted_layout':str(accepted/(p.TOP_SOURCE+'.mag'))}))
        return source

    def test_anchors_for_all_44_actual_gates(self):
        with tempfile.TemporaryDirectory() as d:
            seed=self.make_accepted(Path(d));a=p.get_accepted(seed)
            rows,placement,order,points=p.power_plan(a)
            self.assertEqual(len(rows),22)
            self.assertEqual(len(order),44)
            self.assertEqual(len(points),44)
            for k,v in points.items():
                self.assertTrue(v,f'No drawn Metal1 access for {k}')
            self.assertIn('G0/VDD',points)
            self.assertIn('S3/GND',points)
            self.assertEqual(len(set(placement)),22)

    def test_rail_tcl_is_layered_and_opposite_sides(self):
        for s in ('VDD','GND'):
            tcl=p.route_script('G0',s,(1750,60100),True)
            for l in ('metal1','via1','metal2','via2','metal3','via3','metal4'):
                self.assertIn('paint '+l,tcl)
            self.assertIn(f'port {s} make ',tcl)
            self.assertIn(f'label {s} center metal4',tcl)
        self.assertLess(p.RAILS['GND']['bus_x'],0)
        self.assertGreater(p.RAILS['VDD']['bus_x'],80000)

    def test_init_preserves_sources(self):
        from argparse import Namespace
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);seed=self.make_accepted(d)
            accepted=seed/'accepted'
            original=p.sha(accepted/(p.TOP_SOURCE+'.mag'))
            original_xor=p.sha(accepted/'XOR.mag')
            args=Namespace(resume=None,output=d/'runs')
            work,report,rows,placements,order,points=p.prepare(seed,args)
            self.assertEqual(p.sha(accepted/(p.TOP_SOURCE+'.mag')),original)
            self.assertEqual(p.sha(accepted/'XOR.mag'),original_xor)
            self.assertEqual(p.sha(work/(p.TOP+'.mag')),original)
            self.assertEqual(report['accepted_connections'],[])
            self.assertEqual(len(order),44)

    @staticmethod
    def synth_spice(rows, accepted=(), short=False, missing_signal=None):
        top_ports=list(p.ALL_IO)
        if accepted:top_ports.append('VDD')
        if any(s=='GND' for _,s in accepted):top_ports.append('GND')
        lines=['.subckt '+p.CAND+' '+' '.join(top_ports),
               '.ends '+p.CAND,
               '.subckt AND A B VDD Y GND','.ends AND',
               '.subckt OR A B VDD Y GND','.ends OR',
               '.subckt XOR A B VDD Y GND','.ends XOR']
        committed=set(accepted)
        for r in rows:
            inst=r['magic_instance'];cell=r['cell'];nets=[]
            for pin in ('A','B','VDD','Y','GND'):
                if pin in ('A','B','Y'):
                    col={'A':'input_a','B':'input_b','Y':'logic_output'}[pin]
                    logical=r[col]
                    net=p.OUT_GATE.get('Cout') and 'Cout' if logical=='G3_0' else logical
                    if missing_signal==(inst,pin):net='BAD_SIGNAL'
                elif (inst,pin) in committed:
                    net=pin
                else:
                    net=f'{inst}_{pin}'
                nets.append(net)
            if short and inst=='G0':
                nets[4]='VDD'  # Short G0 VDD and GND
            lines.append('X'+inst+' '+' '.join(nets)+' '+cell)
        return '\n'.join(lines)+'\n'

    def test_connectivity_catches_power_short(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            mag=d/(p.CAND+'.mag')
            # Real I/O declarations are generated here for logic-level testing.
            mag.write_text('\n'.join(['magic','tech sky130A','<< labels >>']+
                 [f'rlabel metal3 1 1 2 2 7 {x}\nport {i} n signal input'
                  for i,x in enumerate(p.ALL_IO,1)]+
                 ['rlabel metal4 1 1 2 2 7 VDD','port 14 n power bidirectional','<< end >>']))
            sp=d/'sp.spice'
            sp.write_text(self.synth_spice(self.rows,[('G0','VDD')]))
            checked=p.audit_connectivity(sp,mag,self.rows,[('G0','VDD')])
            self.assertTrue(checked['passed'],checked['issues'][:3])
            sp.write_text(self.synth_spice(self.rows,[('G0','VDD')],short=True))
            bad=p.audit_connectivity(sp,mag,self.rows,[('G0','VDD')])
            self.assertFalse(bad['passed'])
            self.assertIn('power_short',str(bad['issues']))
            sp.write_text(self.synth_spice(self.rows,[('G0','VDD')],missing_signal=('S0','A')))
            bad=p.audit_connectivity(sp,mag,self.rows,[('G0','VDD')])
            self.assertFalse(bad['passed'])

    def test_reject_bad_candidate_without_overwriting_checkpoint(self):
        from argparse import Namespace
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);source=self.make_accepted(d)
            work,state,rows,placements,order,points=p.prepare(source,Namespace(resume=None,output=d/'runs'))
            orig=p.sha(work/(p.TOP+'.mag'))
            with patch.object(p,'run_magic') as magic_call:
                def stub(work,script,log,exe,rc,timeout):
                    log.write_text('Magic failed to create file')
                    return 1
                magic_call.side_effect=stub
                ret=p.attempt(work,state,rows,placements,'G0','VDD',points['G0/VDD'],
                              'magic',d,1,1)
            self.assertFalse(ret['success'])
            self.assertEqual(p.sha(work/(p.TOP+'.mag')),orig)

if __name__=='__main__':unittest.main()
