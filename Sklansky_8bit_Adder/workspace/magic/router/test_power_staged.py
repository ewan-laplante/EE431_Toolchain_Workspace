"""Static regression tests for delayed Via4 power escape.

These tests prove only generated geometry and candidate ordering, not SKY130
DRC or electrical connectivity. The Docker Magic extractor is authoritative.
"""
import unittest
from pathlib import Path

from route_8bit import (build_power_tap, power_route_plans,
                        power_route_candidates, power_anchor, TOP, BUSES)
from layout_data import read_layout, read_placement


def rectangles(tcl):
    shapes = {}
    box = None
    for raw in tcl.splitlines():
        bits = raw.split()
        if bits[:2] == ['box', 'values']:
            box = tuple(round(float(v.removesuffix('um')) * 100) for v in bits[2:6])
        elif bits[:1] == ['paint']:
            shapes.setdefault(bits[1], []).append(box)
    return shapes


def intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class StagedPowerRoutingTests(unittest.TestCase):
    def test_delayed_via4_moves_up_and_m4_crosses_under_m5(self):
        x,y=159150,73700
        by=93500
        shapes=rectangles(build_power_tap('U_n_AND_04','GND',
                                          (x,y),'m5_late',0,1000))
        self.assertIn((x-40,y-40,x+40,y+1000+40),shapes['metal4'])
        self.assertIn((x-60,y+1000-60,x+60,y+1000+60),shapes['via4'])
        self.assertIn((x-115,y+1000-115,x+115,by+115),shapes['metal5'])
        self.assertNotIn((x-60,y-60,x+60,y+60),shapes['via4'])

    def test_m5_immediate_behavior_preserved(self):
        x,y=159150,73700
        shapes=rectangles(build_power_tap('U_n_AND_04','GND',
                                          (x,y),'m5'))
        self.assertIn((x-60,y-60,x+60,y+60),shapes['via4'])

    def test_staged_escape_does_not_cross_g3_0_m5(self):
        # Geometry from the current checkpoint, filtered to the blocking
        # G3_0 metal5 strip at x~1591um. These rectangles are NOT DRC proof.
        x,y=159150,73700
        blocker=(145885,74155,227875,74385)
        immediate=rectangles(build_power_tap('U_n_AND_04','GND',
                                              (x,y),'m5'))
        staged=rectangles(build_power_tap('U_n_AND_04','GND',
                                           (x,y),'m5_late',0,1000))
        self.assertTrue(any(intersects(r,blocker) for r in immediate['metal5']))
        self.assertFalse(any(intersects(r,blocker) for r in staged['metal5']))

    def test_attempt_budget_explores_distinct_topologies(self):
        plans=power_route_plans('GND')
        self.assertEqual(plans[0],('m5',0,0))
        self.assertEqual(plans[1],('m5_late',0,1000))
        self.assertIn(('m4',0,0),plans[:5])
        self.assertIn(('m5_late',500,1000),plans[:10])
        self.assertEqual(len(set(plans)),len(plans))

    def test_invalid_height_rejected(self):
        with self.assertRaises(ValueError):
            build_power_tap('U_n_AND_04','GND',(159150,73700),'m5_late',0,0)
        with self.assertRaises(ValueError):
            build_power_tap('U_n_AND_04','GND',(159150,93700),'m5_late',0,1000)
        with self.assertRaises(ValueError):
            build_power_tap('U_n_AND_04','GND',(159150,73700),'m5',0,1000)

    def test_checkpoint_geometry_if_available(self):
        # Optional runtime-level geometry smoke test against user's actual
        # 9-tap checkpoint; never writes to it or edits a circuit.
        root=Path('magic/verification/runs/eight_20261202_042729_power_m5')
        if not root.is_dir():
            root=Path(__file__).resolve().parents[3] / 'magic/verification/runs/eight_20261202_042729_power_m5'
        if not root.is_dir():
            self.skipTest('9-tap checkpoint not available')
        layout=root/(TOP+'.mag')
        base=read_layout(layout)[1]
        placed=read_placement(layout)
        anchor=power_anchor(root,placed,'U_n_AND_04','GND',0)
        self.assertEqual(anchor,(159150,73700))
        shapes=rectangles(build_power_tap('U_n_AND_04','GND',anchor,'m5_late',0,1000))
        # Only intended GND bus overlap is allowed at y > 930um.
        for layer in ('metal4','metal5'):
            obstacles=[r for r in base[layer] if r[1]<93000]
            collisions=[(a,b) for a in shapes[layer] for b in obstacles if intersects(a,b)]
            self.assertEqual(collisions,[],f'Unexpected {layer} overlap')

if __name__ == '__main__':
    unittest.main()
