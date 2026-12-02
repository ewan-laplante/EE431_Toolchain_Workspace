from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))

from repair_xor import CANDIDATES, validate_contact_geometry, patch_contact
from power_preflight import patch_xor, audit_xor_logic, audit_xor_power

class XORRepairTests(unittest.TestCase):
    def test_all_contacts_are_on_nand0_a_and_bridges_to_xor_a(self):
        for contact,bridge in CANDIDATES:
            result=validate_contact_geometry(HERE/'input'/'XOR.mag',HERE/'input'/'NAND.mag',contact,bridge)
            self.assertEqual(result['NAND_0_transform'],[0,950])
            self.assertEqual(result['verified_xor_A_segment'],[150,480,780,520])
            self.assertEqual(result['verified_nand0_A_poly'],[100,450,150,900])
            self.assertLess(bridge[3],550)

    def test_patch_adds_one_polycont_and_one_a_locali_bridge(self):
        original=(HERE/'input'/'XOR.mag').read_text()
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            patch_xor(HERE/'input'/'XOR.mag',d/'XOR_power.mag')
            before=(d/'XOR_power.mag').read_text()
            contact,bridge=CANDIDATES[0]
            out=patch_contact(d/'XOR_power.mag',d/'XOR.mag',HERE/'input'/'NAND.mag',contact,bridge)
            after=(d/'XOR.mag').read_text()
            restored=after.replace(out['inserted_contact']+'\n','',1).replace(out['inserted_bridge']+'\n','',1)
            self.assertEqual(restored,before)
            self.assertIn('rlabel metal1 1250 2750 1250 2750 7 VDD',after)
            self.assertIn('rlabel metal1 1300 -1000 1300 -1000 7 GND',after)
            self.assertEqual(original,(HERE/'input'/'XOR.mag').read_text())

    def test_rejects_contact_on_previous_wrong_output_wire(self):
        with self.assertRaisesRegex(ValueError,'access region'):
            validate_contact_geometry(HERE/'input'/'XOR.mag',HERE/'input'/'NAND.mag',
                                      (110,670,140,690),(100,650,220,720))

    def test_rejects_bridge_overlapping_output_wire(self):
        with self.assertRaisesRegex(ValueError,'bridge outside|Contact or bridge outside'):
            validate_contact_geometry(HERE/'input'/'XOR.mag',HERE/'input'/'NAND.mag',
                                      (110,490,140,510),(100,470,220,700))

    def test_rejects_contact_not_on_nand0_poly(self):
        with self.assertRaisesRegex(ValueError,'NAND_0/A input poly'):
            validate_contact_geometry(HERE/'input'/'XOR.mag',HERE/'input'/'NAND.mag',
                                      (200,490,230,510),(195,470,270,530))

    def test_rejects_unknown_nand0_transform(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'XOR.mag'
            p.write_text((HERE/'input'/'XOR.mag').read_text().replace(
                'transform 1 0 0 0 1 950','transform 1 0 0 0 1 999'))
            with self.assertRaisesRegex(ValueError,'Unexpected NAND_0 offset'):
                validate_contact_geometry(p,HERE/'input'/'NAND.mag',CANDIDATES[0][0],CANDIDATES[0][1])

    def test_audit_requires_missing_connection_to_be_repaired(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad=Path(tmp)/'bad.spice'
            bad.write_text('.subckt NAND A B Y VDD GND\n.ends\n'
                           '.subckt XOR A B Y VDD GND\n'
                           'XNAND_0 NAND_0/A B T VDD GND NAND\n'
                           'XNAND_1 A T U VDD GND NAND\n'
                           'XNAND_2 T B V VDD GND NAND\n'
                           'XNAND_3 U V Y VDD GND NAND\n'
                           '.ends\n')
            self.assertFalse(audit_xor_logic(bad)['passed'])
            self.assertTrue(audit_xor_power(bad)['passed'])
            fixed=Path(tmp)/'fixed.spice'
            fixed.write_text(bad.read_text().replace('NAND_0/A B T','A B T'))
            self.assertTrue(audit_xor_logic(fixed)['passed'])

    def test_contact_is_not_claimed_verified_by_static_geometry(self):
        # Static geometric predicates never claim DRC or extraction success.
        p=validate_contact_geometry(HERE/'input'/'XOR.mag',HERE/'input'/'NAND.mag',
                                    *CANDIDATES[0])
        self.assertNotIn('drc',p)
        self.assertNotIn('extracted',p)

if __name__=='__main__':
    unittest.main()
