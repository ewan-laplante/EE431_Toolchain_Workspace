import tempfile
import unittest
from pathlib import Path

from logicforge.builder import build_project
from logicforge.workflows import add_testbench
from repair_pins import repair

ROOT = Path(__file__).resolve().parent.parent
CELLS = ROOT / 'examples/cells'
CV = next((ROOT / 'examples/cv').glob('4_bit*.cv'))
PRIMITIVES = ('ipin.sym', 'opin.sym', 'iopin.sym', 'lab_pin.sym')


class XschemPinsTests(unittest.TestCase):
    def build(self, path):
        return Path(build_project(CV, [CELLS], path, {
            'project_name': 'PinsCheck',
            'reference': {'type': 'preset', 'name': 'adder'},
            'testbench': {'quick_vectors': 8, 'full_max_input_bits': 10},
        })['workspace'])

    def test_generated_schematic_and_tb_resolve_locally_without_xschemrc(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = self.build(Path(tmp))
            for folder in ('sch', 'sch/devices', 'devices'):
                for primitive in PRIMITIVES:
                    self.assertTrue((workspace / folder / primitive).is_file())
            main = (workspace / 'sch/PinsCheck_custom.sch').read_text()
            tb = (workspace / 'sch/PinsCheck_custom_tb_quick.sch').read_text()
            for name in ('ipin.sym', 'opin.sym', 'iopin.sym', 'lab_pin.sym'):
                self.assertIn('C {' + name + '}', main)
            self.assertIn('C {lab_pin.sym}', tb)
            self.assertNotIn('C {devices/lab_pin.sym}', tb)
            # This test must not depend on setup_libraries.py being run.
            import subprocess, sys
            p = subprocess.run([sys.executable, 'scripts/verify_workspace.py'], cwd=workspace,
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_missing_local_pin_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = self.build(Path(tmp))
            (ws / 'sch/ipin.sym').unlink()
            import subprocess, sys
            p = subprocess.run([sys.executable, 'scripts/verify_workspace.py'], cwd=ws,
                               capture_output=True, text=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn('missing ipin.sym', p.stdout)

    def test_repair_old_schematic_and_leave_custom_cells_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = self.build(Path(tmp))
            sch = ws / 'sch/PinsCheck_custom.sch'
            old = sch.read_text().replace('C {ipin.sym}', 'C {devices/ipin.sym}').replace(
                'C {lab_pin.sym}', 'C {devices/lab_pin.sym}')
            sch.write_text(old)
            gate = ws / 'sch/AND.sch'
            before = gate.read_bytes()
            for name in PRIMITIVES:
                (ws/'sch'/name).unlink()
            outcome = repair(ws)
            self.assertIn(sch.name, outcome['updated_schematics'])
            self.assertEqual(gate.read_bytes(), before)
            self.assertIn('C {ipin.sym}', sch.read_text())
            self.assertEqual(repair(ws)['updated_schematics'], [])
            self.assertTrue((ws / 'docs/pin_repair_backup/PinsCheck_custom.sch').is_file())
            self.assertTrue((ws / 'sch/ipin.sym').is_file())

    def test_add_testbench_adds_local_symbols_to_old_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = self.build(Path(tmp))
            for name in PRIMITIVES:
                (ws/'sch'/name).unlink()
                (ws/'sch/devices'/name).unlink()
            # Existing quick testbench is present; use a new mode.
            add_testbench(ws, CV, {'reference': {'type': 'preset', 'name': 'adder'}},
                          mode='custom', module='PinsCheck_custom')
            self.assertTrue((ws/'sch/ipin.sym').exists())
            self.assertTrue((ws/'sch/devices/lab_pin.sym').exists())


if __name__ == '__main__':
    unittest.main()
