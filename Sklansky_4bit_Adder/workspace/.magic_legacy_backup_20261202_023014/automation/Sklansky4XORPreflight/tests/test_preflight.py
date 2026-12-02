import sys
from pathlib import Path
import tempfile
import unittest

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
from power_preflight import patch_xor, spice_subckts, audit_xor_power, audit_xor_logic, ANCHORS, REPLACE
from layout_data import read_layout

class PowerPinTests(unittest.TestCase):
    def test_clone_only_patches_labels(self):
        original=HERE/'input'/'XOR.mag'
        with tempfile.TemporaryDirectory() as temp:
            modified=Path(temp)/'XOR.mag'
            report=patch_xor(original,modified)
            before=original.read_text()
            after=modified.read_text()
            self.assertEqual(len(report),2)
            for name,(x,y) in ANCHORS.items():
                self.assertNotIn(REPLACE[name],after)
                self.assertIn(f'rlabel metal1 {x} {y} {x} {y} 7 {name}',after)
            # The only changed data is two existing power label lines.
            for name,(x,y) in ANCHORS.items():
                before=before.replace(REPLACE[name],f'rlabel metal1 {x} {y} {x} {y} 7 {name}')
            self.assertEqual(before,after)
    def test_power_anchors_on_top_level_metal(self):
        _,metal=read_layout(HERE/'input'/'XOR.mag')
        for x,y in ANCHORS.values():
            self.assertTrue(any(a<x<c and b<y<d for a,b,c,d in metal['metal1']))
    def test_power_audit_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'one.spice'
            p.write_text('.subckt NAND A B Y VDD GND\n.ends\n'
                         '.subckt XOR A B Y VDD GND\n'
                         'XNAND_0 x y n1 VDD GND NAND\n'
                         'XNAND_1 x y n2 VDD GND NAND\n'
                         'XNAND_2 x y n3 VDD GND NAND\n'
                         'XNAND_3 x y Y VDD GND NAND\n'
                         '.ends\n')
            self.assertTrue(audit_xor_power(p)['passed'])
    def test_power_audit_detects_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'one.spice'
            p.write_text('.subckt NAND A B Y VDD GND\n.ends\n'
                         '.subckt XOR A B Y VDD GND\n'
                         'XNAND_0 x y n1 VDD GND NAND\n'
                         'XNAND_1 x y n2 VDD GND NAND\n'
                         'XNAND_2 x y n3 vdd_wrong GND NAND\n'
                         'XNAND_3 x y Y VDD GND NAND\n'
                         '.ends\n')
            self.assertFalse(audit_xor_power(p)['passed'])

    def test_logic_good(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'good.spice'
            p.write_text('.subckt NAND A B Y VDD GND\n.ends\n'
                         '.subckt XOR A B Y VDD GND\n'
                         'XNAND_0 A B T VDD GND NAND\n'
                         'XNAND_1 A T U VDD GND NAND\n'
                         'XNAND_2 T B V VDD GND NAND\n'
                         'XNAND_3 U V Y VDD GND NAND\n'
                         '.ends\n')
            self.assertTrue(audit_xor_logic(p)['passed'])
    def test_logic_floating_nand_a(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bad.spice'
            p.write_text('.subckt NAND A B Y VDD GND\n.ends\n'
                         '.subckt XOR A B Y\n'
                         'XNAND_0 NAND_0/A B T VDD VSUBS NAND\n'
                         'XNAND_1 A T U VDD VSUBS NAND\n'
                         'XNAND_2 T B V VDD VSUBS NAND\n'
                         'XNAND_3 U V Y VDD VSUBS NAND\n'
                         '.ends\n')
            result=audit_xor_logic(p)
            self.assertFalse(result['passed'])
            self.assertIn('NAND_0/A',result['issues'][0])

if __name__=='__main__':unittest.main()
