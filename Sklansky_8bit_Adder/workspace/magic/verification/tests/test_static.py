import unittest,sys,csv, tempfile,shutil,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'placer'))
sys.path.insert(0,str(ROOT/'router'))
import place_extension as pl
from shared import cells_and_nets,route_m2m3,top_ports
from layout_data import read_placement
from route_8bit import build_power_link,build_power_tap,BUSES,signal_order

SOURCE=Path('/mnt/data/Sklansky4IncrementalRouter/input')

class EightBitStaticTests(unittest.TestCase):
 def test_xschem_csv_mapping(self):
  rows=pl.read_csvs();mapping=pl.validate_schematics(rows)
  self.assertEqual(len(rows),54)
  self.assertEqual(len(mapping),32)
  self.assertEqual(sum(r['cell']=='XOR' for r in rows),15)
  self.assertEqual(sum(r['cell']=='AND' for r in rows),27)
  self.assertEqual(sum(r['cell']=='OR' for r in rows),12)
 def test_lower_relabel(self):
  s='<< labels >>\nrlabel metal3 100 200 100 200 7 Cout\nport 13 n signal\nrlabel metal3 100 220 100 220 7 A0\nport 1 w signal\n'
  r=pl.adjust_lower_ports(s)
  self.assertIn('7 G3_0\n',r)
  self.assertNotIn('port 13',r)
  self.assertEqual(top_ports(Path(self._write_temp(r))),{'A0':'metal3'})
 def _write_temp(self,data):
  p=Path(tempfile.mkstemp(suffix='.mag')[1]);p.write_text(data);self.addCleanup(p.unlink);return p
 def test_power_bus_safe(self):
  self.assertGreater(BUSES['GND'],(1400+11*175+100)*100)
  t=build_power_link()
  self.assertIn('paint metal5',t)
  self.assertIn('paint via4',t)
  self.assertIn('3850.550um',t)
  self.assertIn('paint via3',build_power_tap('U_G4','VDD',(141000,73000)))
 def test_graph_and_routing_schema(self):
  if not (SOURCE/'Sklansky_4bit_Placed.mag').exists():self.skipTest('local 4bit seed not accessible')
  with tempfile.TemporaryDirectory() as td:
   tmp=Path(td)
   for cell in pl.CELLS:
    source=ROOT.parent/'Sklansky8PlacementStarter'/'cells'/(cell+'.mag')
    shutil.copy2(source,tmp/(cell+'.mag'))
   data=pl.read_csvs();pl.validate_schematics(data)
   upper=pl.staged_rows(data,175,105,1400)
   src=(SOURCE/'Sklansky_4bit_Placed.mag').read_text()
   # Append valid Magic instance records without touching the 4-bit seed.
   for row in upper:
    x=row['x_um']*100;y=row['y_um']*100
    src+=f'use {row["cell"]} {row["magic_instance"]}\ntransform 1 0 {x} 0 1 {y}\nbox {x} {y} {x+1} {y+1}\n'
   (tmp/'Sklansky_8bit_Combined.mag').write_text(src)
   with (tmp/'placement_map.csv').open('w',newline='') as f:
    fields=['magic_instance','cell','logic_output','input_a','input_b','origin']
    writer=csv.DictWriter(f,fields);writer.writeheader()
    writer.writerows([{k:r[k] for k in fields} for r in data])
   rows,placed,cell_data,nets,lower,remain=cells_and_nets(tmp)
   self.assertEqual((len(rows),len(placed),len(nets),len(lower),len(remain)),(54,54,70,17,28))
   self.assertEqual(set(['G3_0','P3_0'])<=remain,True)
   self.assertEqual(len(signal_order(nets,remain)),28)
   self.assertIn('paint metal3',route_m2m3('P3_0',nets['P3_0'],110000)[0])

if __name__=='__main__':unittest.main()
