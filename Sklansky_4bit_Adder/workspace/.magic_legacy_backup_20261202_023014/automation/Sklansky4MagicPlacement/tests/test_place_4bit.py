import csv
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import place_4bit as p


class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.w = Path(self.temp.name) / 'workspace'
        (self.w / 'sch').mkdir(parents=True)
        (self.w / 'magic' / 'cells').mkdir(parents=True)
        shutil.copy2(ROOT / 'reference' / 'Sklansky_4bit_custom_SKY130.sch', self.w / 'sch' / 'Sklansky_4bit_custom_SKY130.sch')
        for name in p.REQUIRED_CELLS:
            child = {'XOR': 'NAND', 'AND': 'NAND', 'OR': 'NOR'}.get(name)
            contents = f'magic\ntech sky130A\n{("use " + child + " child_0" + chr(10)) if child else ""}<< end >>\n'
            (self.w / 'magic' / 'cells' / (name + '.mag')).write_text(contents)
        self.cv = ROOT / 'reference' / '4bit_sklansky.cv'
        self.csv = ROOT / 'reference' / 'gate_connections.csv'

    def test_all_exact_22_and_name_identity(self):
        gates = p.parse_gates(self.cv, self.csv)
        p.topo_stages(gates)
        self.assertEqual(len(gates), 22)
        self.assertEqual(dict(__import__('collections').Counter(g['cell'] for g in gates)), {'AND': 11, 'XOR': 7, 'OR': 4})
        self.assertEqual(max(g['stage'] for g in gates), 5)
        self.assertIn('P3_2_and_G1_0', {g['magic_instance'] for g in gates})
        self.assertIn('G1_0', {g['magic_instance'] for g in gates})
        self.assertEqual(len({g['magic_instance'] for g in gates}), 22)
        p.validate_xschem(self.w, gates)

    def test_generated_tcl_and_map(self):
        out = self.w / 'magic' / 'automation' / 'out'
        code = p.main(['--workspace', str(self.w), '--cv', str(self.cv), '--connections', str(self.csv),
                       '--output-dir', str(out), '--no-magic'])
        self.assertEqual(code, 0)
        tcl = (out / 'place_all.tcl').read_text()
        self.assertEqual(tcl.count('identify '), 22)
        self.assertEqual(tcl.count('set newinst [getcell '), 22)
        self.assertIn('identify P1_and_G0', tcl)
        with (out / 'placement_map.csv').open() as handle:
            self.assertEqual(len(list(csv.DictReader(handle))), 22)
        self.assertEqual(p.sha256(out / 'XOR.mag'), p.sha256(self.w / 'magic' / 'cells' / 'XOR.mag'))

    def test_no_overwrite(self):
        out = self.w / 'out'
        argv = ['--workspace', str(self.w), '--output-dir', str(out), '--no-magic']
        self.assertEqual(p.main(argv), 0)
        self.assertEqual(p.main(argv), 1)

    def test_bad_cv_fails_before_writing(self):
        import json
        d = json.loads(self.cv.read_text())
        d['scopes'][0]['XorGate'][0]['label'] = 'not a real gate'
        broken = self.w / 'broken.cv'
        broken.write_text(json.dumps(d))
        target = self.w / 'no_output'
        self.assertEqual(p.main(['--workspace', str(self.w), '--cv', str(broken), '--output-dir', str(target), '--no-magic']), 1)
        self.assertFalse(target.exists())


    def test_mock_magic_driver_writes_verified_layout(self):
        # Exercises the orchestration and 22-instance .mag readback without a real Magic binary.
        bin_dir = self.w / 'mock_bin'
        bin_dir.mkdir()
        script = bin_dir / 'magic'
        script.write_text(r'''#!/usr/bin/env python3
import pathlib, re, sys
lines = sys.stdin.read().splitlines()
pairs=[]
for i, line in enumerate(lines):
    hit=re.search(r'set newinst \[getcell (AND|OR|XOR) child ll parent ll\]', line)
    if hit:
        match=re.match(r'identify (\w+)', lines[i+2])
        if match is None:
            sys.exit(2)
        pairs.append((hit.group(1), match.group(1)))
pathlib.Path('Sklansky_4bit_Placed.mag').write_text('magic\n' + ''.join(f'use {c} {n}\n' for c,n in pairs) + '<< end >>\n')
print('PLACEMENT_DRC_ERRORS: 0')
print('MAGIC_PLACEMENT_OK')
''')
        script.chmod(0o755)
        rc = self.w / 'sky130A.magicrc'
        rc.write_text('# mocked rc')
        old_path = os.environ.get('PATH', '')
        old_rc = os.environ.get('MAGIC_RC')
        os.environ['PATH'] = str(bin_dir) + os.pathsep + old_path
        os.environ['MAGIC_RC'] = str(rc)
        try:
            out = self.w / 'placed'
            self.assertEqual(p.main(['--workspace', str(self.w), '--output-dir', str(out)]), 0)
            self.assertEqual(len([line for line in (out / 'Sklansky_4bit_Placed.mag').read_text().splitlines()
                                  if line.startswith('use ')]), 22)
            self.assertIn('"status": "PLACED_DRC_0"', (out / 'placement_manifest.json').read_text())
        finally:
            os.environ['PATH'] = old_path
            if old_rc is None:
                os.environ.pop('MAGIC_RC', None)
            else:
                os.environ['MAGIC_RC'] = old_rc

    def test_missing_dependency_fails(self):
        (self.w / 'magic' / 'cells' / 'XOR.mag').write_text('magic\nuse WHOOPS whoops_0\n<< end >>\n')
        target = self.w / 'no_output'
        self.assertEqual(p.main(['--workspace', str(self.w), '--output-dir', str(target), '--no-magic']), 1)
        self.assertFalse(target.exists())

    def test_changed_schematic_fails(self):
        sch = self.w / 'sch' / 'Sklansky_4bit_custom_SKY130.sch'
        sch.write_text(sch.read_text().replace('name=x22', 'name=x999'))
        target = self.w / 'no_output'
        self.assertEqual(p.main(['--workspace', str(self.w), '--output-dir', str(target), '--no-magic']), 1)
        self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
