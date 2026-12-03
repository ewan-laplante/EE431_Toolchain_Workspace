"""Offline smoke tests. Magic remains the authority for final verification."""
import pathlib
import tempfile
import unittest

from signal_maze import Obstacles, crossblock_signal_candidate
from layout_data import Terminal
from shared import square

class SignalMazeTests(unittest.TestCase):
    def t(self,name,x,y):
        return Terminal('T',name,'B','poly',x,y,x,y,'AND')

    def test_blocked_source_m4_is_rejected(self):
        source=(20000,20000)
        old={'metal4':[square(*source,1000)]}
        tcl,shapes,info=crossblock_signal_candidate(old,'T',[self.t('sink',50000,30000)],source)
        self.assertIsNone(tcl)
        self.assertIsNone(shapes)
        self.assertEqual(info['reason'],'Source via3 M4 landing blocked')

    def test_clear_two_sink_fanout_attaches_source(self):
        source=(20000,20000)
        sinks=[self.t('A',50000,30000),self.t('B',60000,10000)]
        tcl,shapes,info=crossblock_signal_candidate({},'T',sinks,source)
        self.assertIsNotNone(tcl)
        self.assertEqual(info['branches'],2)
        self.assertEqual(len(shapes['via2']),2)
        self.assertEqual(len(shapes['via3']),3)
        self.assertIn('save Sklansky_16bit_Candidate',tcl)

    def test_obstacle_crossing_is_avoided(self):
        source=(20000,30000)
        # A narrow vertical M4 obstacle must be avoided, not painted across.
        old={'metal4':[(35000,15000,35700,36000)]}
        tcl,shapes,info=crossblock_signal_candidate(old,'T',[self.t('sink',50000,30000)],source)
        self.assertIsNotNone(tcl,info)
        obs=Obstacles(old)
        self.assertTrue(all(obs.clear(4,r) for r in shapes['metal4']))
        self.assertTrue(all(obs.clear(5,r) for r in shapes.get('metal5',())))

    def test_verified_checkpoint_if_present(self):
        # Optional integration smoke test using the real 66-net checkpoint.
        work=pathlib.Path('magic/verification/runs/sixteen_20261202_064520')
        if not work.is_dir():
            self.skipTest('Real placed checkpoint not in this test environment')
        from shared import TOP,cells_and_nets
        from layout_data import read_layout
        from route_16bit import reserve_unrouted_terminal_access,reserved_terminal_collision
        import json
        rows,placements,cells,nets,lower,remaining=cells_and_nets(work)
        labels,old=read_layout(work/(TOP+'.mag'))
        source=labels['G7_0'][0]
        anchor=((source.x1+source.x2)//2,(source.y1+source.y2)//2)
        sinks=[t for t in nets['G7_0'] if t.pin!='Y']
        tcl,shapes,info=crossblock_signal_candidate(old,'G7_0',sinks,anchor)
        self.assertIsNotNone(tcl,info)
        self.assertEqual(info['branches'],9)
        obs=Obstacles(old)
        self.assertTrue(all(obs.clear(4,r) for r in shapes['metal4']))
        self.assertTrue(all(obs.clear(5,r) for r in shapes.get('metal5',())))
        s=json.loads((work/'routing_progress.json').read_text())
        guard=reserve_unrouted_terminal_access(nets,remaining,s['routed_internal'],'G7_0')
        self.assertIsNone(reserved_terminal_collision(shapes,guard))

if __name__ == '__main__':unittest.main()
