"""Tests for dynamic power detour search. Magic verification still required."""
import unittest
from pathlib import Path
from unittest.mock import patch
from route_8bit import (TOP, build_power_tap, power_route_candidates,
                        _power_high_layer_clear, _power_painted_high_layers)

ANCHOR=(159150,63200)
# Geometry consistent with G6's Metal4 and G6/G3_0 Metal5 crossings.
OBSTACLES={
    'metal4': [(157665,63730,177040,63810), (176960,53140,177040,74701)],
    'metal5': [(145885,63655,227875,63885), (145885,74155,227875,74385)],
}

class PowerDetourTests(unittest.TestCase):
    def test_immediate_power_crossing_rejected(self):
        direct=build_power_tap('U_test','GND',ANCHOR,'m5',0)
        self.assertFalse(_power_high_layer_clear(direct,OBSTACLES,'GND'))

    def test_delayed_power_crossing_rejected(self):
        staged=build_power_tap('U_test','GND',ANCHOR,'m5_late',0,1000)
        self.assertFalse(_power_high_layer_clear(staged,OBSTACLES,'GND'))

    def test_away_from_both_signal_spans_is_clear(self):
        tcl=build_power_tap('U_test','GND',ANCHOR,'m5',-15000)
        self.assertTrue(_power_high_layer_clear(tcl,OBSTACLES,'GND'))
        shapes=_power_painted_high_layers(tcl)
        self.assertTrue(any(r[0]<145885 for r in shapes['metal5']))
        self.assertTrue(any(r[0]<159150<r[2] for r in shapes['metal4']))

    def test_candidate_search_prioritizes_clear_lateral_path(self):
        def anchor(_work,_placements,_inst,_supply,index):
            return ANCHOR if index==0 else None
        with patch('route_8bit.read_layout',return_value=({},OBSTACLES)), \
             patch('route_8bit.power_anchor',side_effect=anchor):
            candidate=next(power_route_candidates(Path('/tmp'),{},'U_test','GND'))
        pt,mode,offset,escape=candidate
        self.assertEqual(pt,ANCHOR)
        self.assertEqual(mode,'m5')
        self.assertLess(offset,-13000)
        self.assertEqual(escape,0)

    def test_existing_power_bus_overlap_exempted_only_near_bus(self):
        tcl=build_power_tap('U_test','GND',ANCHOR,'m5',-15000)
        with_bus={**OBSTACLES,'metal5':OBSTACLES['metal5']+[(-25000,93385,385000,93615)]}
        self.assertTrue(_power_high_layer_clear(tcl,with_bus,'GND'))
        with_signal={**OBSTACLES,'metal5':OBSTACLES['metal5']+[(143950,90000,144300,90200)]}
        self.assertFalse(_power_high_layer_clear(tcl,with_signal,'GND'))

if __name__=='__main__':unittest.main()
