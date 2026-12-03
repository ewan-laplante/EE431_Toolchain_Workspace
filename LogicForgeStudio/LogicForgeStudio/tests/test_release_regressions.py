"""Regression coverage for real-world workspace failures reported by users."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from logicforge.builder import build_project
from logicforge.circuit import CircuitError

BASE = Path(__file__).resolve().parent.parent
CV = next((BASE / 'examples/cv').glob('4_bit*'))
CELLS = BASE / 'examples/cells'
CFG = {'project_name': 'StableProject', 'reference': {'type': 'preset', 'name': 'adder'},
       'testbench': {'full_max_input_bits': 8, 'quick_vectors': 8}}


class WorkspaceReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def build(self, config=None, overwrite=False):
        return build_project(CV, [CELLS], self.root / 'output', config or CFG,
                             overwrite=overwrite)

    def test_model_configuration_fixes_quoted_marker_and_is_idempotent(self):
        result = self.build()
        root = Path(result['workspace'])
        model = self.root / 'models.lib.spice'
        model.write_text('.lib tt\n.endl tt\n')
        script = root / 'scripts/configure_models.py'
        modes = json.loads((root / 'docs/sim_modes.json').read_text())
        self.assertGreaterEqual(len(modes), 2)
        example = root / 'sch' / f"{modes['quick']['testbench']}.sch"
        self.assertIn('value="* LOGICFORGE_MODEL_CONFIG_BEGIN', example.read_text())
        original_paths = {mode: root / 'sch' / f"{info['testbench']}.sch" for mode, info in modes.items()}
        for iteration in range(2):
            result = subprocess.run([sys.executable, str(script), str(model)], cwd=root,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            for path in original_paths.values():
                text = path.read_text()
                self.assertEqual(text.count('.lib ' + str(model.resolve()) + ' tt'), 1)
                self.assertEqual(text.count('* LOGICFORGE_MODEL_CONFIG_BEGIN'), 1)
                self.assertEqual(text.count('* LOGICFORGE_MODEL_CONFIG_END'), 1)
        self.assertEqual(iteration, 1)

    def test_broken_second_model_marker_does_not_modify_first_testbench(self):
        output = self.build()
        root = Path(output['workspace'])
        model = self.root / 'models.lib.spice'
        model.write_text('.lib tt\n.endl tt\n')
        modes = json.loads((root / 'docs/sim_modes.json').read_text())
        paths = [root / 'sch' / f"{info['testbench']}.sch" for info in modes.values()]
        self.assertGreaterEqual(len(paths), 2)
        original = paths[0].read_bytes()
        paths[1].write_text(paths[1].read_text().replace('* LOGICFORGE_MODEL_CONFIG_END', 'BROKEN MARKER'))
        result = subprocess.run([sys.executable, 'scripts/configure_models.py', str(model)],
                                cwd=root, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('marker', result.stderr.lower())
        self.assertEqual(paths[0].read_bytes(), original)

    def test_failed_overwrite_preserves_existing_workspace_and_existing_zip(self):
        first = self.build()
        workspace = Path(first['workspace'])
        archive = Path(first['zip'])
        schematic = workspace / 'sch/StableProject_custom.sch'
        old_schematic = schematic.read_bytes()
        old_archive = archive.read_bytes()
        bad = {**CFG, 'reference': {'type': 'expressions', 'outputs': {
            'S': '0', 'G3_0': '0', 'P3_0': '0'}}}
        with self.assertRaises((CircuitError, ValueError)):
            self.build(bad, overwrite=True)
        self.assertEqual(schematic.read_bytes(), old_schematic)
        self.assertEqual(archive.read_bytes(), old_archive)
        self.assertEqual(list((self.root / 'output').glob('StableProject_backup_*')), [])
        self.assertFalse(list((self.root / 'output').glob('.StableProject_staging_*')))

    def test_successful_overwrite_keeps_backup_and_zip_is_current(self):
        first = self.build()
        original = Path(first['workspace']) / 'README.md'
        original.write_text(original.read_text() + '\nCUSTOM USER NOTES\n')
        second = self.build(overwrite=True)
        root = self.root / 'output'
        backup = list(root.glob('StableProject_backup_*'))
        self.assertEqual(len(backup), 1)
        self.assertIn('CUSTOM USER NOTES', (backup[0] / 'workspace/README.md').read_text())
        self.assertNotIn('CUSTOM USER NOTES', (Path(second['workspace']) / 'README.md').read_text())
        import zipfile
        with zipfile.ZipFile(second['zip']) as z:
            self.assertIn('StableProject/workspace/README.md', z.namelist())
            self.assertNotIn('CUSTOM USER NOTES', z.read('StableProject/workspace/README.md').decode())

    def test_skip_reference_check_does_not_run_unrequested_check(self):
        cfg = {**CFG, 'steps': {'reference_check': False, 'testbench': True},
               'reference': {'type': 'expressions', 'outputs': {
                   'S': '0', 'G3_0': '0', 'P3_0': '0'}}}
        out = self.build(cfg)
        self.assertFalse(out['steps']['reference_check'])
        self.assertIn('Independent reference check', (Path(out['workspace']) / 'README.md').read_text())
        self.assertIn('quick', out['vector_counts'])

    def test_waveform_checker_rejects_invalid_analog_data(self):
        out = self.build()
        root = Path(out['workspace'])
        mode = json.loads((root / 'docs/sim_modes.json').read_text())['quick']
        with (root / 'docs' / mode['vector_file']).open() as f:
            vector_rows = list(csv.DictReader(f))
        cols = mode['inputs'] + mode['outputs']
        wave = root / 'simulation_results' / mode['waveform']
        lines = []
        for i, row in enumerate(vector_rows):
            for fraction in (.01, .5, .8, .9):
                t = (i + fraction) * mode['period_ns'] * 1e-9
                volts = [str(int(row[name]) * mode['vdd']) for name in cols]
                lines.append(' '.join([str(t)] + volts))
        wave.write_text('\n'.join(lines)+'\n')
        cmd = [sys.executable, 'scripts/verify_waveforms.py', str(wave), '--mode', 'quick']
        good = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        self.assertEqual(good.returncode, 0, good.stderr)
        lines[0] = lines[0].replace(' ', ' ', 1)  # keep row format intact
        lines.insert(3, lines[2])
        wave.write_text('\n'.join(lines)+'\n')
        bad = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn('non-increasing', bad.stderr)

    def test_invalid_cell_build_leaves_no_partial_project(self):
        with self.assertRaises(CircuitError):
            build_project(CV, [], self.root / 'output', CFG)
        target = self.root / 'output'
        self.assertFalse((target / 'StableProject').exists())
        self.assertFalse(list(target.glob('.StableProject_staging_*')))

if __name__ == '__main__':
    unittest.main()

class BrowserApiReliabilityTests(unittest.TestCase):
    def test_build_with_package_step_disabled_succeeds_without_download(self):
        import base64
        import threading
        import urllib.request
        from http.server import ThreadingHTTPServer
        from logicforge.server import Handler
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                url = f'http://127.0.0.1:{server.server_port}'
                with urllib.request.urlopen(url + '/') as response:
                    self.assertEqual(response.status, 200)
                    self.assertIn('LogicForge', response.read().decode())
                cv_file = BASE / 'examples/cv/generated_xor.cv'
                request = {
                    'cv': {'name': 'xor.cv', 'data': base64.b64encode(cv_file.read_bytes()).decode()},
                    'cell_dir': str(CELLS),
                    'out': str(root),
                    'config': {'project_name': 'NoPackage',
                               'reference': {'type': 'expressions', 'outputs': {'Y': 'A ^ B'}},
                               'steps': {'testbench': False, 'package': False}}
                }
                payload = json.dumps(request).encode()
                call = urllib.request.Request(url + '/api/build', payload,
                                              headers={'Content-Type': 'application/json'}, method='POST')
                with urllib.request.urlopen(call) as response:
                    result = json.loads(response.read())
                self.assertTrue(result['ok'], result)
                self.assertIsNone(result['download'])
                self.assertTrue(Path(result['workspace']).is_dir())
                self.assertFalse(list(root.glob('*Workspace.zip')))
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=3)
