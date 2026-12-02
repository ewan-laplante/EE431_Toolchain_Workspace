"""Static-only tests for long-net Metal5 escape and conservative screening.

These DO NOT substitute for Magic DRC, SPICE extraction, or Netgen LVS.
"""
import unittest
from types import SimpleNamespace

from shared import (route_m5_overpass, static_overlap_with_terminal_access,
                    square, segment)
from route_8bit import internal_mode_order, geometric_route_available


def t(x, y, layer='locali'):
    return SimpleNamespace(x=x, y=y, layer=layer)


class Metal5RoutingTests(unittest.TestCase):
    def setUp(self):
        self.terminals = [t(32980, 60600), t(192720, 53270, 'poly')]

    def test_m5_generates_full_via_stack_and_wide_bus(self):
        tcl, shapes = route_m5_overpass('demo', self.terminals, 113000)
        self.assertEqual(len(shapes['via4']), 2)
        self.assertEqual(len(shapes['metal5']), 5)
        self.assertIn('paint via4', tcl)
        self.assertIn('paint metal5', tcl)
        self.assertIn('save Sklansky_8bit_Candidate', tcl)
        self.assertEqual(shapes['via4'][0], square(32980,60600,60))
        self.assertEqual(shapes['metal4'][0], square(32980,60600,145))

    def test_m5_can_cross_old_m4_without_electrical_contact(self):
        _, new = route_m5_overpass('demo', self.terminals, 113000)
        # M4 rectangle crosses the M5 horizontal bus but is not at a via4.
        old = {'metal4': [(97960,53938,98040,61662)]}
        self.assertFalse(static_overlap_with_terminal_access(
            new,old,self.terminals,layers=('metal2','metal3','metal4','metal5')))

    def test_m5_route_cannot_cross_existing_m5_wire(self):
        _, new = route_m5_overpass('demo', self.terminals, 113000)
        old = {'metal5': [(97960,53938,98040,61662)]}
        self.assertTrue(static_overlap_with_terminal_access(
            new,old,self.terminals,layers=('metal2','metal3','metal4','metal5')))

    def test_old_cross_net_m2_segment_is_screened(self):
        points = self.terminals
        # The old collision waiver for P3_0/G3_0 let this through.
        new = {'metal2':[segment(32980,60600,113000,60600,10)]}
        old = {'metal2':[(47952,60582,48008,60628)]}
        self.assertTrue(static_overlap_with_terminal_access(
            new,old,points,layers=('metal2','metal3')))

    def test_terminal_centered_existing_m2_tap_can_be_audited(self):
        points = [t(63779,62054)]
        new={'metal2':[square(63779,62054,34)]}
        old={'metal2':[(63751,62036,63761,62072)]}
        self.assertFalse(static_overlap_with_terminal_access(
            new,old,points,layers=('metal2','metal3')))

    def test_long_span_prefers_m5(self):
        self.assertEqual(internal_mode_order(self.terminals)[0], 'm5')
        self.assertEqual(internal_mode_order([t(0,0),t(10000,0)])[0], 'm2m3')

    def test_viable_m5_candidate_from_saved_geometry(self):
        # Minimal representative M4 barrier and competing M2 segment.
        old={'metal4':[(97960,53938,98040,61662)],
             'metal2':[(47952,60582,48008,60628)]}
        cand=geometric_route_available('P3_0',self.terminals,old,[],mode='m5')
        self.assertEqual(cand['trunk_um'], 1130.0)


if __name__=='__main__':unittest.main()
