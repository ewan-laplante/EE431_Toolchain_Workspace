"""Static tests for the M4/M5 power-tap proposal; Magic still required."""
import unittest
from route_8bit import build_power_tap, PWR_Y, BUSES


def paint_rectangles(tcl):
    out = {}
    box = None
    for line in tcl.splitlines():
        tokens = line.split()
        if tokens[:2] == ['box', 'values']:
            box = tuple(round(float(v.removesuffix('um')) * 100) for v in tokens[2:6])
        elif tokens[:1] == ['paint']:
            out.setdefault(tokens[1], []).append(box)
    return out


class PowerM5RoutingTests(unittest.TestCase):
    def test_ground_has_no_far_horizontal_m4_route(self):
        x, y = 141650, 73700
        rects = paint_rectangles(build_power_tap('U_G4', 'GND', (x, y), 'm5'))
        self.assertEqual(rects['via4'], [(x-60,y-60,x+60,y+60)])
        self.assertIn((x-115,y-115,x+115,PWR_Y['GND']+115), rects['metal5'])
        self.assertTrue(all(r[2]<x+500 for r in rects['metal4']))
        self.assertNotIn('G6', build_power_tap('U_G4', 'GND', (x,y), 'm5'))

    def test_legacy_m4_remains_available(self):
        x, y = 141650, 73700
        rects = paint_rectangles(build_power_tap('U_G4', 'GND', (x, y), 'm4'))
        self.assertNotIn('via4', rects)
        self.assertIn((x-38,y-38,BUSES['GND']+38,y+38), rects['metal4'])

    def test_vdd_m5_land_on_m4_bus_through_via4(self):
        x, y = 141900, 75200
        rects = paint_rectangles(build_power_tap('U_G4', 'VDD', (x,y), 'm5'))
        bx, by = BUSES['VDD'], PWR_Y['VDD']
        self.assertIn((bx-60,by-60,bx+60,by+60), rects['via4'])
        self.assertIn((bx-145,by-145,bx+145,by+145), rects['metal4'])
        self.assertIn((bx-155,by-155,bx+155,by+155), rects['metal5'])

    def test_shifted_gnd_track_has_m4_escape(self):
        x, y = 141650, 73700
        rects = paint_rectangles(build_power_tap('U_G4', 'GND', (x,y), 'm5', 500))
        self.assertIn((x-40,y-40,x+500+40,y+40), rects['metal4'])
        self.assertIn((x+500-60,y-60,x+500+60,y+60), rects['via4'])

    def test_invalid_mode_fails(self):
        with self.assertRaises(ValueError):
            build_power_tap('U_G4', 'GND', (141650,73700), 'invalid')


if __name__ == '__main__':
    unittest.main()
