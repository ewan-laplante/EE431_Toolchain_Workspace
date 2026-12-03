"""Transient simulation deck, validation, and verification regressions."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest

from logicforge.circuit import CircuitError
from logicforge.physical_simulation import prepare_simulation, run_simulation


class PhysicalSimulationTests(unittest.TestCase):
    def setUp(self):
        project = Path(__file__).resolve().parents[1]
        temporary = tempfile.TemporaryDirectory(prefix="test-simulation-", dir=project)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.workspace = self.root / "work"
        (self.workspace / "netlists").mkdir(parents=True)
        (self.workspace / "simulation").mkdir()
        self.process = self.root / "pdk"
        model = self.process / "libs.tech" / "ngspice" / "sky130.lib.spice"
        model.parent.mkdir(parents=True)
        model.write_text(".lib tt\n.endl tt\n")
        self.reference = self.workspace / "netlists" / "reference.spice"
        self.reference.write_text(
            "* Generated source deck\n.subckt XorInversion Out VSS Data<1> VPWR\n"
            "Bdrive Out VSS v=V(VPWR,VSS)-V(Data<1>,VSS)\n.ends XorInversion\n.end\n"
        )
        self.graph = {
            "name": "XorInversion", "power": {"power": "VPWR", "ground": "VSS"},
            "instances": [{"kind": "NotGate", "subcircuit": "inv", "pins": {"A": "a", "Y": "out"},
                           "physical_roles": {"A": "input", "Y": "output"}}],
            "ports": [
                {"name": "Data<1>", "net": "a", "direction": "input"},
                {"name": "Out", "net": "out", "direction": "output"},
                {"name": "VPWR", "net": "VPWR", "direction": "power"},
                {"name": "VSS", "net": "VSS", "direction": "ground"},
            ],
        }
        self.vectors = self.workspace / "simulation" / "vectors.csv"

    def test_deck_uses_original_formal_port_order_and_safe_aliases(self):
        result = prepare_simulation(self.workspace, self.graph, self.process)
        self.assertEqual(result["status"], "PREPARED")
        self.assertEqual(result["vector_count"], 2)
        self.assertEqual(result["oracle"], "normalized_gate_connectivity")
        deck = (self.workspace / result["testbench"]).read_text()
        self.assertIn("XLF lf_port_0 0 lf_port_2 lf_vdd XorInversion", deck)
        self.assertIn("wrdata transient.dat v(lf_port_0)", deck)
        expected = (self.workspace / result["expected"]).read_text()
        self.assertEqual(expected, "Data<1>,Out\n0,1\n1,0\n")

    def test_uploaded_csv_ignores_metadata_and_checks_required_binary_values(self):
        self.vectors.write_text("out,Label,data<1>\n1,first case,0\n0,second case,1\n")
        result = prepare_simulation(self.workspace, self.graph, self.process)
        self.assertEqual(result["oracle"], "uploaded_vectors")
        self.vectors.write_text("data<1>,out\n0,2\n")
        with self.assertRaisesRegex(CircuitError, "needs 0 or 1 for Out"):
            prepare_simulation(self.workspace, self.graph, self.process)

    def test_actionable_diagnostics_for_unsupported_controls_and_supplies(self):
        self.reference.write_text(self.reference.read_text().replace(".ends", ".control\n.ends"))
        with self.assertRaisesRegex(CircuitError, "Unsupported simulation statement.*control"):
            prepare_simulation(self.workspace, self.graph, self.process)
        self.reference.write_text(self.reference.read_text().replace(".control\n", ""))
        self.graph["power"] = {"power": "VPWR", "ground": "VPWR"}
        with self.assertRaisesRegex(CircuitError, "distinct power and ground"):
            prepare_simulation(self.workspace, self.graph, self.process)

    @unittest.skipUnless(shutil.which("ngspice"), "requires ngspice")
    def test_ngspice_reports_real_voltage_checks_and_preserves_mismatch(self):
        result = run_simulation(self.workspace, self.graph, self.process)
        self.assertEqual(result["status"], "PASS")
        self.assertGreater(result["minimum_threshold_margin_volts"], 0.5)
        self.vectors.write_text("Data<1>,Out\n0,0\n")
        with self.assertRaisesRegex(CircuitError, "Simulation failed 1 output checks"):
            run_simulation(self.workspace, self.graph, self.process)
        report = json.loads((self.workspace / "simulation" / "verification.json").read_text())
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["failures"][0]["observed"], 1)
        self.assertEqual(report["failures"][0]["expected"], 0)


if __name__ == "__main__":
    unittest.main()
