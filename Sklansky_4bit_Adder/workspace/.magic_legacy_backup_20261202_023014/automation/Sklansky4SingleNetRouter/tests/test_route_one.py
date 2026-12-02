import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import route_one as rt


class SingleNetRouterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src=ROOT/'input'
        cls.rows=list(csv.DictReader((cls.src/'placement_map.csv').open()))
        cls.placements=rt.read_placement(cls.src/'Sklansky_4bit_Placed.mag')
        cls.cells={name:rt.read_layout(cls.src/(name+'.mag')) for name in rt.CELL_NAMES}
        cls.nets=rt.signal_nets(cls.rows,cls.placements,cls.cells)

    def test_recovered_placement_has_correct_instances(self):
        self.assertEqual(22,len(self.placements))
        self.assertEqual({row['magic_instance'] for row in self.rows},set(self.placements))
        self.assertEqual(self.placements['G0'].cell,'AND')
        self.assertEqual(self.placements['S3'].cell,'XOR')

    def test_signal_nets_counts(self):
        self.assertEqual(30,len(self.nets))
        self.assertEqual(25,sum(len(tt)>=2 for tt in self.nets.values()))
        self.assertEqual(61,sum(len(tt) for tt in self.nets.values() if len(tt)>=2))

    def test_G0_exact_connectivity(self):
        self.assertEqual({(t.inst,t.pin) for t in self.nets['G0']},
                         {('G0','Y'),('P1_and_G0','B'),('S1','B')})

    def test_G0_coordinate_transforms(self):
        vals={(t.inst,t.pin):(t.x,t.y,t.layer) for t in self.nets['G0']}
        self.assertEqual(vals[('G0','Y')],(2980,60600,'locali'))
        self.assertEqual(vals[('P1_and_G0','B')],(15220,50770,'poly'))
        self.assertEqual(vals[('S1','B')],(15730,71930,'poly'))

    def test_all_internal_nets_have_accessible_terminals(self):
        for n,terminals in self.nets.items():
            if not any(t.pin=='Y' for t in terminals) or len(terminals)<2:
                continue
            for t in terminals:
                self.assertIn(t.layer,{'poly','locali','metal1'})
                self.assertTrue(t.x>-10000)

    def test_G0_tcl_is_real_layers_and_saves_separate_file(self):
        s,report=rt.emit('G0',self.nets['G0'],'Sklansky_4bit_Placed_G0_Trial')
        self.assertIn('paint metal2',s)
        self.assertIn('paint metal3',s)
        self.assertIn('paint polycont',s)
        self.assertIn('paint viali',s)
        self.assertIn('paint via1',s)
        self.assertIn('paint via2',s)
        self.assertIn('save Sklansky_4bit_Placed_G0_Trial',s)
        self.assertIn('PHYSICAL_ROUTE_DRC_ERRORS',s)
        self.assertFalse(report['signal_connectivity_verified'])
        self.assertFalse(report['power_routed'])

    def test_empty_source_net_rejected(self):
        # G0 is routable; A0 is primary-input-only and must not be routed
        # until a proper top-level IO/pad has been added.
        self.assertFalse(any(t.pin=='Y' for t in self.nets['A0']))

    def test_source_files_unchanged_by_generation(self):
        path=self.src/'Sklansky_4bit_Placed.mag'
        before=path.read_bytes()
        rt.emit('G0',self.nets['G0'],'test')
        self.assertEqual(before,path.read_bytes())


if __name__=='__main__': unittest.main()
