"""Static regression tests; no Magic or imported 8-bit layout required."""
import csv,sys,re,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
WORK=HERE.parent.parent
sys.path.insert(0,str(HERE/'router'))
from power_maze import _axes,GND_Y,VDD_X,VDD_Y
from shared import TOP,EXT_IN,EXT_OUT,ALL_FINAL_PORTS,metal_supply_connections

class Static16bitTests(unittest.TestCase):
    def test_extension_csv(self):
        with (WORK/'docs/circuitverse_gate_connections.csv').open(newline='') as f: rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),75)
        self.assertEqual(len({r['xschem_output_net'] for r in rows}),75)
        self.assertEqual({r['gate_type'] for r in rows},{'AndGate','OrGate','XorGate'})
        outputs={r['xschem_output_net'] for r in rows}
        ext_inputs={r[x] for r in rows for x in ('input_1','input_2')} - outputs
        self.assertEqual(ext_inputs,{f'{p}{i}' for p in ('A','B') for i in range(8,16)}|{'G7_0'})
    def test_full_port_contract(self):
        self.assertEqual(TOP,'Sklansky_16bit_Combined')
        self.assertEqual((len(EXT_IN),len(EXT_OUT),len(ALL_FINAL_PORTS)),(16,9,51))
    def test_supply_bus_goals(self):
        # The maze lands 10 um inside the horizontal VDD rail to avoid
        # the congested geometry at the original bus endpoint.
        self.assertEqual((VDD_X,VDD_Y,GND_Y),(399000,200000,220000))
        self.assertIn(GND_Y,_axes((550000,50000),'GND')[1])
        xs,ys=_axes((550000,50000),'VDD')
        self.assertIn(VDD_X,xs);self.assertIn(VDD_Y,ys)
    def test_full_Xschem_hierarchy(self):
        text=(WORK/'sch/Sklansky_16bit_custom_SKY130.sch').read_text()
        self.assertIn('name=xLOW8',text)
        self.assertIn('name=xUP8',text)
        self.assertIn('lab=G7_0',text)
        text=(WORK/'sch/Sklansky_16bit_extension_custom_SKY130.sch').read_text()
        self.assertEqual(len(re.findall(r'^C \{(?:AND|OR|XOR)\.sym\}',text,re.M)),75)

    def test_physical_ground_excludes_substrate_aliases(self):
        with TemporaryDirectory() as tmp:
            ext=Path(tmp)/'top.ext'
            ext.write_text('substrate "VSUBS" 0 0 0 0 space\n'
                           'merge "open_gate/GND" "open_gate/VSUBS"\n'
                           'merge "open_gate/VSUBS" "VSUBS"\n'
                           'merge "VSUBS" "GND"\n'
                           'merge "wired_gate/GND" "m5_route#"\n'
                           'equiv "m5_route#" "GND"\n'
                           'merge "open_gate/VDD" "VDD"\n')
            rows=[{'magic_instance':name} for name in ('open_gate','wired_gate')]
            self.assertEqual(metal_supply_connections(ext,rows),
                             {'wired_gate/GND','open_gate/VDD'})

if __name__=='__main__':unittest.main()
