"""Offline safety/regression tests for the optional power maze fallback."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from power_maze import (RectangleIndex, astar_power, build_maze_power_tcl,
                        maze_variants, VIA4_HALF, VIA3_HALF, GND_Y)
from route_8bit import power_maze_candidates, try_power
from power_maze import MazeRoute
from layout_data import read_layout, read_placement


class PowerMazeTests(unittest.TestCase):
    def test_source_m4_obstruction_requires_m3_escape(self):
        anchor=(159150,42245)
        # The source is on Metal1/M3, but a long M4 signal crosses the pad.
        # A planner that assumes a direct terminal Via3 will short the signal.
        old={'metal2':[], 'metal3':[],
             'metal4':[(141606,42162,385040,42238)],
             'metal5':[(149000,74150,230000,74400),
                       (-25115,93385,385115,93615)]}
        route=astar_power(old,'GND',anchor)
        self.assertIsNotNone(route)
        self.assertEqual(route.points[0],(*anchor,3))
        self.assertEqual(route.points[-1][1:],(GND_Y,5))
        layer_changes=[(a,b) for a,b in zip(route.points,route.points[1:])
                       if a[2]!=b[2]]
        self.assertTrue(any(a[2]==3 and b[2]==4 and a[:2]!=anchor
                            for a,b in layer_changes))
        self.assertTrue(any({a[2],b[2]}=={4,5} for a,b in layer_changes))
        script=build_maze_power_tcl('U_TEST','GND',anchor,route)
        self.assertIn('paint via3',script)
        self.assertIn('paint via4',script)
        self.assertIn('paint metal5',script)
        self.assertIn('save Sklansky_8bit_Candidate',script)
        self.assertNotIn('drc off',script)

    def test_via4_and_via3_pads_are_drawn(self):
        old={'metal2':[],'metal3':[], 'metal4':[],
             'metal5':[(-25115,93385,385115,93615)]}
        start=(155000,55000)
        result=astar_power(old,'GND',start)
        self.assertIsNotNone(result)
        script=build_maze_power_tcl('U_TEST','GND',start,result)
        lines=script.splitlines()
        self.assertEqual(lines.count('paint via4'),1)
        self.assertEqual(lines.count('paint via3'),1)
        # Correct Via4 (>= 1.18um) and Via3 source escape sizes.
        self.assertIn('paint via4',script)
        self.assertEqual(VIA4_HALF,60)
        self.assertEqual(VIA3_HALF,24)

    def test_existing_gnd_bus_is_a_goal_not_an_obstacle(self):
        old={'metal3':[],'metal4':[],
             'metal5':[(-25115,93385,385115,93615)]}
        idx=RectangleIndex(old,'GND')
        self.assertTrue(idx.clear(5,(157000,93400,157200,93500)))
        idx2=RectangleIndex(old,'VDD')
        self.assertFalse(idx2.clear(5,(157000,93400,157200,93500)))

    def test_m4_signal_is_never_exempted_as_power_bus(self):
        old={'metal3':[],'metal4':[(150000,50000,160000,50100)],'metal5':[]}
        idx=RectangleIndex(old,'GND')
        self.assertFalse(idx.clear(4,(155000,50010,155100,50020)))

    def test_rejects_blocked_source_even_if_target_reachable(self):
        old={'metal2':[(159000,42100,159300,42400)],
             'metal3':[], 'metal4':[], 'metal5':[]}
        self.assertIsNone(astar_power(old,'GND',(159150,42245)))

    def test_maze_variants_are_unique(self):
        old={'metal2':[], 'metal3':[], 'metal4':[], 'metal5':[]}
        routes=list(maze_variants(old,'GND',(155000,65000),limit=4))
        self.assertGreaterEqual(len(routes),1)
        self.assertEqual(len(routes),len({r.points for r in routes}))

    def test_maze_integrates_after_four_legacy_attempts(self):
        """No A* result bypasses the same audited commit gate as legacy."""
        point=(155000,55000)
        candidate=MazeRoute(((155000,55000,3),(155000,55000,4),
                             (155000,55000,5),(155000,93500,5)),
                             cost=45000,expanded=10)
        attempts=[]
        with TemporaryDirectory() as tmp:
            work=Path(tmp)
            def fake_magic(work,tcl,log,rc,timeout):
                attempts.append(tcl)
                (work/'Sklansky_8bit_Candidate.mag').write_text('magic\n')
                return 0
            def fake_commit(*args,**kwargs):
                return ('PWR_MAZE_SAVED' in attempts[-1],
                        {'failure':'unusable prior legacy path'})
            with (patch('route_8bit.power_route_candidates',return_value=iter(
                        [(point,'m4',0,0)]*8)),
                  patch('route_8bit.power_maze_candidates',return_value=iter(
                        [(point,candidate)])),
                  patch('route_8bit.magic',side_effect=fake_magic),
                  patch('route_8bit.commit_candidate',side_effect=fake_commit)):
                ok,details=try_power(work,{},[],set(),None,'U_TEST','GND',
                                     None,10,10,power_maze=True)
            self.assertTrue(ok)
            self.assertEqual(len(attempts),5)
            self.assertEqual(details['mode'],'maze')

    def test_checkpoint_geometry_if_available(self):
        # When the historical 9-tap source exists, replay the exact gate
        # geometry that motivated M3 source escape. Optional in user install.
        p=Path(__file__).resolve().parents[2]/'testdata'/'magic'/'verification'/'runs'/'eight_20261202_042729_power_m5'
        if not (p/'Sklansky_8bit_Combined.mag').is_file():
            self.skipTest('Historical 9-tap snapshot not bundled in patch')
        old=read_layout(p/'Sklansky_8bit_Combined.mag')[1]
        placed=read_placement(p/'Sklansky_8bit_Combined.mag')
        result=list(power_maze_candidates(p,placed,'U_P7_6','GND',max_paths=1))
        self.assertTrue(result, 'Expected M3 escape for the saved U_P7_6/GND obstruction')
        anchor,route=result[0]
        self.assertEqual(route.points[0],(*anchor,3))


if __name__=='__main__':
    unittest.main()
