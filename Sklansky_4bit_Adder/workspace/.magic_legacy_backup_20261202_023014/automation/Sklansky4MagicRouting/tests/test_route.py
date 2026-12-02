import csv
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

PACKAGE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('r', PACKAGE / 'route_4bit.py')
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)
PLACEMENT_CSV = Path('/mnt/data/Sklansky4MagicPlacement/reference/example_placement_map.csv')


class TestRouting(unittest.TestCase):
    def test_labels(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'XOR.mag'
            p.write_text('magic\n<< labels >>\nrlabel metal1 0 0 8 1 3 A\nrlabel metal1 0 2 8 3 3 B\nrlabel metal1 10 2 14 3 3 Y\n<< end >>\n')
            names = [v['name'] for v in r.labels_from_magic(p)]
            self.assertEqual(names, ['A', 'B', 'Y'])

    def make_placement(self, folder, missing=None):
        p = Path(folder)
        p.mkdir(parents=True, exist_ok=True)
        shutil.copy(PLACEMENT_CSV, p / 'placement_map.csv')
        rows = r.read_csv(p / 'placement_map.csv')
        content = ['magic', '<< end >>']
        content += [f'use {x["cell"]} {x["magic_instance"]}' for x in rows]
        (p / 'Sklansky_4bit_Placed.mag').write_text('\n'.join(content))
        for cell in r.CELL_KINDS:
            labels = ''
            if cell in ('AND', 'OR', 'XOR'):
                labels = '\n'.join(f'rlabel metal1 {i} 0 {i+2} 2 3 {pin}' for i, pin in enumerate(['A', 'B', 'Y']))
            if missing == cell:
                labels = ''
            (p / f'{cell}.mag').write_text('magic\n<< labels >>\n' + labels + '\n<< end >>')
        return p

    def test_net_format_and_size(self):
        rows = r.read_csv(PLACEMENT_CSV)
        aliases = {cell: {role: role for role in r.SIGNAL_PINS + r.SUPPLY_PINS} for cell in ('AND','OR','XOR')}
        nets = r.build_nets(rows, aliases)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'adder.net'
            routed = r.write_nets(nets, p)
            self.assertEqual(len(nets), 30)
            self.assertEqual(len(routed), 25)
            self.assertTrue(p.read_text().startswith(' Netlist File\n\n'))
            self.assertIn('G0/Y\nP1_and_G0/B', p.read_text())
            self.assertNotIn('S3/Y', p.read_text())
            self.assertEqual(len({term for n in routed for term in n['terminals']}), sum(n['count'] for n in routed))

    def test_placed_names_valid(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.make_placement(d)
            rows = r.read_csv(p / 'placement_map.csv')
            self.assertEqual(len(r.crosscheck_placement(p / 'Sklansky_4bit_Placed.mag', rows)), 22)
            conns = r.read_csv(r.BUNDLED_CONNECTIONS)
            r.validate_design(rows, conns)

    def test_preparation_writes_no_new_layout(self):
        with tempfile.TemporaryDirectory() as folder:
            placement = self.make_placement(Path(folder) / 'placement_runs' / 'placed_test')
            code = r.main(['--placement', str(placement)])
            self.assertEqual(code, 0)
            out_dir = next((Path(folder) / 'routing_runs').iterdir())
            self.assertTrue((out_dir / 'route_signals.tcl').is_file())
            self.assertTrue((out_dir / 'pin_audit.json').is_file())
            self.assertEqual(len(json.loads((out_dir / 'routing_nets.json').read_text())), 25)
            self.assertFalse((out_dir / r.CANDIDATE).exists())
            self.assertEqual(len(r.read_csv(out_dir / 'placement_map.csv')), 22)

    def test_missing_physical_pin_stops_route(self):
        with tempfile.TemporaryDirectory() as folder:
            placement = self.make_placement(Path(folder) / 'placement_runs' / 'placed_test', missing='XOR')
            code = r.main(['--placement', str(placement)])
            self.assertEqual(code, 2)
            out_dir = next((Path(folder) / 'routing_runs').iterdir())
            self.assertFalse((out_dir / 'route_signals.tcl').exists())

    def test_mismatched_connection_stops(self):
        with tempfile.TemporaryDirectory() as folder:
            placement = self.make_placement(Path(folder) / 'placement_runs' / 'placed_test')
            with (Path(folder) / 'bad.csv').open('w', newline='') as fh:
                rows = r.read_csv(r.BUNDLED_CONNECTIONS)
                rows[1]['Logic Output'] = 'INCORRECT'
                writer = csv.DictWriter(fh, fieldnames=rows[0].keys())
                writer.writeheader();writer.writerows(rows)
            self.assertEqual(r.main(['--placement', str(placement), '--connections', str(Path(folder)/'bad.csv')]), 1)

    def test_tcl(self):
        rows = r.read_csv(PLACEMENT_CSV)
        script = r.tcl_for_routing(rows)
        self.assertIn('route netlist Sklansky_4bit_Signal_Routes', script)
        self.assertIn('drc list count total', script)
        self.assertNotIn('MAGIC_ROUTING_PASS', script)


if __name__ == '__main__':
    unittest.main()
