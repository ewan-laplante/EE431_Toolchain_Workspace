"""Static/geometric checks for DRC-rebuild patch; not a Magic LVS substitute."""
from pathlib import Path
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
MAGIC=HERE.parent
sys.path.insert(0,str(MAGIC/'router'))
from contact_recipe import terminal_escape_layers


class ContactAndDRCPatchTests(unittest.TestCase):
    def test_terminal_enclosures_and_contact_order(self):
        for signal_layer in ('poly','locali','metal1'):
            data=terminal_escape_layers(signal_layer)
            layers=dict(data)
            self.assertGreaterEqual(layers['metal1']-layers['viali'],6) if 'viali' in layers else None
            self.assertGreaterEqual(layers['metal1']-layers['via1'],3)
            self.assertGreaterEqual(layers['metal2']-layers['via1'],3)
            if 'polycont' in layers:
                self.assertGreaterEqual(layers['poly']-layers['polycont'],8)
                self.assertGreaterEqual(layers['locali']-layers['polycont'],8)
            self.assertLess(data.index(('via1',layers['via1'])),len(data))
        with self.assertRaises(ValueError):
            terminal_escape_layers('metal4')

    def test_auditors_require_forced_drc(self):
        for rel in ('placer/place_4bit.py','router/internal/route_batch.py',
                    'router/io/route_io.py','router/power/route_power.py',
                    'verification/pipeline.py'):
            source=(MAGIC/rel).read_text()
            self.assertIn('drc check',source,rel)
            self.assertIn('box values -500um -200um 1400um 1100um',source,rel)
            self.assertLess(source.index('drc check'),source.rindex('drc list count total'),rel)

    def test_isolated_stage_includes_shared_recipe(self):
        sys.path.insert(0,str(HERE))
        import pipeline
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('internal','io','power'):
                out=pipeline.stage_code(name,Path(tmp))
                self.assertTrue((out/'contact_recipe.py').exists())

    def test_six_source_masters_are_unchanged(self):
        sys.path.insert(0,str(HERE))
        import pipeline
        for cell,expected_hash in pipeline.EXPECTED.items():
            self.assertEqual(pipeline.digest(MAGIC/'cells'/f'{cell}.mag'),expected_hash)


if __name__=='__main__':
    unittest.main()
