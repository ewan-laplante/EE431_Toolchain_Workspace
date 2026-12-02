"""Regression tests for VDD same-net landing recognition in the A* planner.

These are geometry/candidate tests, not replacements for Magic DRC or LVS.
"""
import unittest
from pathlib import Path
from power_maze import RectangleIndex, astar_power, build_maze_power_tcl
from layout_data import read_layout, read_placement
from route_8bit import power_anchor, _power_painted_high_layers


class VddLandingTests(unittest.TestCase):
    @staticmethod
    def fragmented_vdd():
        # Magic subdivides a continuous metal conductor into adjacent boxes.
        # The vertical piece joins a box below the known landing, but doesn't
        # contain (120000, 91000) itself.
        return {
            'metal2': [], 'metal3': [], 'metal5': [],
            'metal4': [
                (97915, 90960, 120090, 91040),
                (119910, 91040, 120090, 91090),
                (119910, 90910, 120090, 90960),
                (119960, 75238, 120040, 90910),
                (120400, 90920, 120500, 91080),  # disconnected signal
            ],
        }

    def test_contiguous_vdd_fragments_do_not_block_bus_goal(self):
        index = RectangleIndex(self.fragmented_vdd(), 'VDD')
        self.assertEqual(len(index.vdd_m4), 4)
        self.assertTrue(index.clear(4, (119960, 90960, 120040, 91040)))
        self.assertTrue(index.clear(4, (119990, 90880, 120010, 90900)))

    def test_nearby_disconnected_metal4_remains_obstacle(self):
        index = RectangleIndex(self.fragmented_vdd(), 'VDD')
        self.assertFalse(index.clear(4, (120410, 90960, 120490, 91020), extra=0))
        self.assertNotIn((120400, 90920, 120500, 91080), index.vdd_m4)

    def test_missing_vdd_landing_fails_closed(self):
        boxes = {'metal4': [(119960, 75238, 120040, 90910)]}
        idx = RectangleIndex(boxes, 'VDD')
        self.assertFalse(idx.vdd_m4)
        self.assertFalse(idx.clear(4, (119990, 90800, 120010, 90850)))

    def test_gnd_path_screening_unchanged(self):
        rail = (-25115, 93385, 385115, 93615)
        idx = RectangleIndex({'metal5': [rail]}, 'GND')
        self.assertTrue(idx.clear(5, (160000, 93400, 160100, 93500)))
        self.assertFalse(RectangleIndex({'metal5': [rail]}, 'VDD').clear(
            5, (160000, 93400, 160100, 93500)))

    def test_actual_18_tap_checkpoint_if_available(self):
        # Optional test using the user's existing accepted 18-tap checkpoint.
        run = Path(__file__).resolve().parent.parent / 'verification/runs/eight_20261202_042729_power_maze'
        if not (run/'Sklansky_8bit_Combined.mag').exists():
            self.skipTest('18-tap checkpoint unavailable')
        old = read_layout(run/'Sklansky_8bit_Combined.mag')[1]
        placements = read_placement(run/'Sklansky_8bit_Combined.mag')
        anchor = power_anchor(run, placements, 'U_P7_4', 'VDD', 0)
        self.assertIsNotNone(anchor)
        route = astar_power(old, 'VDD', anchor)
        self.assertIsNotNone(route, 'VDD target must not be falsely blocked')
        self.assertEqual(route.points[0], (*anchor, 3))
        self.assertEqual(route.points[-1], (120000, 91000, 4))
        self.assertTrue(any(a[2] == 3 and b[2] == 4 and a[:2] != anchor
                            for a, b in zip(route.points, route.points[1:])))
        tcl = build_maze_power_tcl('U_P7_4', 'VDD', anchor, route)
        idx = RectangleIndex(old, 'VDD')
        for layer, num in (('metal4', 4), ('metal5', 5)):
            for rect in _power_painted_high_layers(tcl)[layer]:
                self.assertTrue(idx.clear(num, rect, extra=0),
                                f'{layer} collision: {rect}')


if __name__ == '__main__':
    unittest.main()
