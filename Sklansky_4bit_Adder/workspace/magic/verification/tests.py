import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import pipeline
import prepare_reference

ROOT=Path(__file__).resolve().parent.parent

class PortableWorkspaceTests(unittest.TestCase):
    def test_gate_masters_match_verified_hashes(self):
        for cell,expected in pipeline.EXPECTED.items():
            self.assertEqual(pipeline.digest(ROOT/'cells'/f'{cell}.mag'),expected)

    def test_netfile_regeneration(self):
        mapfile=ROOT/'placer/reference/example_placement_map.csv'
        if not mapfile.is_file():
            self.skipTest('Original historical placement fixture unavailable')
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'net.net'
            rows=pipeline.make_netfile(mapfile,out)
            self.assertEqual(len(rows),22)
            groups=set()
            block=[]
            for line in out.read_text().splitlines()+['']:
                if '/' in line:
                    block.append(line)
                elif block:
                    groups.add(frozenset(block));block=[]
            self.assertEqual(len(groups),25)
            orig=ROOT/'verification/reference/example_original_signal_nets.net'
            past=set();block=[]
            for line in orig.read_text().splitlines()+['']:
                if '/' in line:block.append(line)
                elif block:past.add(frozenset(block));block=[]
            self.assertEqual(groups,past)

    def test_imported_reference_preserves_definition_bodies(self):
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory)/'original.spice'
            header='.subckt Sklansky_4bit_custom_SKY130 A0 B0 A1 B1 A2 B2 A3 B3 S0 S1 S2 S3 G3_0 P3_0 VDD GND'
            chunks=[header,'X21 G3_0 P3_0 A0 VDD GND OR','.ends Sklansky_4bit_custom_SKY130']
            for n in ['AND','OR','XOR','NAND','Inverter','NOR']:
                chunks.extend([f'.subckt {n} A Y VDD GND','X1 A Y VDD GND some_model',f'.ends {n}'])
            source.write_text('\n'.join(chunks)+'\n.end\n')
            original=source.read_bytes()
            real=prepare_reference.HERE
            try:
                prepare_reference.HERE=Path(directory)
                output=prepare_reference.build(source)
            finally:prepare_reference.HERE=real
            text=output.read_text()
            self.assertIn('X21 Cout P3_0 A0 VDD GND OR',text)
            self.assertIn('S3 Cout VDD GND',text)
            self.assertEqual(original,source.read_bytes())

    def test_no_phantom_lvs_success_when_reference_missing(self):
        from unittest.mock import patch
        with patch.object(pipeline,'ROOT',ROOT), patch.object(pipeline,'HERE',Path('/nonexistent/verification')):
            with self.assertRaises(RuntimeError): pipeline.preflight(False)

if __name__=='__main__':unittest.main()
