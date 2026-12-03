"""Regression tests for direct schematic input and shared physical connectivity."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from logicforge.circuit import CircuitError
from logicforge.physical_circuit import (
    bind_library, graph_from_dict, load_csv, load_xschem, parse_spice_graph, spice_subcircuits,
)
from logicforge.physical_library import (
    discover_physical_libraries, pdk_path, physical_library, read_magic_cell, write_csv_reference,
)


ROOT = Path(__file__).resolve().parents[1]

SPICE = """* a non-adder two-input NAND feeding an inverter in a nested block
**.subckt top enable payload
*+ result bias return
*.ipin enable
*.ipin payload
*.opin result
*.iopin bias
*.iopin return
xblock result payload bias enable return branch
**.ends
.subckt branch z second h first l
xN second h first l pending MyNand
xI pending z l h MyInv
.ends branch
** sym_path: /original/symbols/CustomNand.sym
.subckt MyNand SECOND HIGH FIRST LOW OUT
*.ipin FIRST
*.ipin SECOND
*.opin OUT
*.iopin HIGH
*.iopin LOW
M0 OUT FIRST LOW LOW nfet
.ends MyNand
.subckt MyInv IN OUT LOW HIGH
*.ipin IN
*.opin OUT
*.iopin HIGH
*.iopin LOW
M0 OUT IN LOW LOW nfet
.ends MyInv
.end
"""

MAPPINGS = {
    'CustomNand': {
        'cell': 'physical_nand',
        'pins': {'FIRST': 'P', 'SECOND': 'Q', 'OUT': 'Z', 'HIGH': 'HI', 'LOW': 'LO'},
        'kind': 'NandGate',
    },
    'MyInv': {'cell': 'physical_inv', 'pins': {'IN': 'P', 'OUT': 'Z', 'HIGH': 'HI', 'LOW': 'LO'},
              'kind': 'NotGate'},
}

INV_SCH = """v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
C {sky130_stdcells/inv_1.sym} 0 0 0 0 {name=xg[1:0] VGND=VSS VNB=VSS VPB=VCC VPWR=VCC}
C {devices/ipin.sym} -40 0 0 0 {name=p1 lab=I[1:0]}
C {devices/opin.sym} 40 0 0 0 {name=p2 lab=O[1:0]}
C {devices/iopin.sym} 0 -100 0 0 {name=p3 lab=VCC}
C {devices/iopin.sym} 0 100 0 0 {name=p4 lab=VSS}
"""


def magic_cell(path, ports, *, technology='sky130A', dependency=None):
    lines = ['magic', f'tech {technology}', 'timestamp 123']
    if dependency:
        lines.extend((f'use {dependency} child_0', 'timestamp 123',
                      'transform 1 0 0 0 1 0', 'box 0 0 10 10'))
    lines.append('<< labels >>')
    for index, (pin, kind, direction) in enumerate(ports, 1):
        lines.extend((f'rlabel metal1 {index} 0 {index + 1} 1 1 {pin}',
                      f'port {index} n {kind} {direction}'))
    lines.append('<< end >>')
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


class PhysicalConnectivityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='test-physical-', dir=ROOT)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cells = self.root / 'cells'
        self.cells.mkdir()
        common = [('P', 'signal', 'input'), ('Z', 'signal', 'output'),
                  ('HI', 'power', 'bidirectional'), ('LO', 'ground', 'bidirectional')]
        magic_cell(self.cells / 'physical_nand.mag', [*common, ('Q', 'signal', 'input')],
                   dependency='physical_inv')
        magic_cell(self.cells / 'physical_inv.mag', common)

    def test_hierarchy_tracks_authoritative_formal_order_and_symbol_alias(self):
        graph = parse_spice_graph(SPICE, 'top', mappings=MAPPINGS)
        self.assertEqual([p.name for p in graph.ports], ['enable', 'payload', 'result', 'bias', 'return'])
        nand, inv = graph.instances
        self.assertEqual(nand.name, 'xblock/xN')
        self.assertEqual(nand.symbol, 'CustomNand')
        self.assertEqual(nand.pins, {'SECOND': 'payload', 'HIGH': 'bias', 'FIRST': 'enable',
                                     'LOW': 'return', 'OUT': 'xblock.pending'})
        self.assertEqual(inv.pins['IN'], 'xblock.pending')
        self.assertEqual(graph.internal_nets, ('xblock.pending',))
        self.assertFalse(graph.ready)
        bound = bind_library(graph, mappings=MAPPINGS, cell_dir=self.cells)
        self.assertTrue(bound.ready)
        self.assertEqual(bound.power, {'power': 'bias', 'ground': 'return'})
        self.assertEqual(bound.instances[0].physical_pins['FIRST'], 'P')
        self.assertEqual(bound.instances[0].physical_roles['LOW'], 'ground')
        self.assertEqual(set(bound.cell_files), {'physical_nand', 'physical_inv'})
        self.assertEqual(graph_from_dict(json.loads(json.dumps(bound.to_dict()))), bound)

    def test_spice_reports_unsupported_hierarchy_and_parameter_overrides(self):
        malformed = [
            (SPICE.replace('xI pending z l h MyInv', 'xI pending z l MyInv'), 'supplies 3 pins'),
            (SPICE.replace('xI pending z l h MyInv', 'xI pending z l h Missing'), 'missing SPICE subcircuit'),
            (SPICE.replace('xblock result payload bias enable return branch',
                           'xblock result payload bias enable return branch params: size=2'), 'Parameterized SPICE instance'),
            (SPICE.replace('.ends branch', '.ends wrong'), 'SPICE .ends names wrong'),
            (SPICE.replace('xI pending z l h MyInv', 'xI z second h first l branch'), 'Recursive SPICE hierarchy'),
            (SPICE.replace('xI pending z l h MyInv', 'R1 pending z 1k'), 'Unsupported SPICE element R1'),
        ]
        for source, error in malformed:
            with self.subTest(error=error), self.assertRaisesRegex(CircuitError, error):
                parse_spice_graph(source, 'top', mappings=MAPPINGS)

    def test_physical_mapping_validates_ports_roles_and_dependencies(self):
        graph = parse_spice_graph(SPICE, 'top', mappings=MAPPINGS)
        bad = {**MAPPINGS, 'MyInv': {**MAPPINGS['MyInv'], 'pins': {
            **MAPPINGS['MyInv']['pins'], 'IN': 'Z', 'OUT': 'P',
        }}}
        with self.assertRaisesRegex(CircuitError, 'is input.*is output'):
            bind_library(graph, mappings=bad, cell_dir=self.cells)
        self.assertEqual(read_magic_cell(self.cells / 'physical_nand.mag').children, ('physical_inv',))
        (self.cells / 'physical_inv.mag').unlink()
        with self.assertRaisesRegex(CircuitError, 'Missing Magic cell physical_inv.mag'):
            bind_library(graph, mappings=MAPPINGS, cell_dir=self.cells)

    def test_incorrect_supplies_are_reported_by_actual_connections(self):
        graph = parse_spice_graph(SPICE.replace('xI pending z l h', 'xI pending z l l'), 'top', mappings=MAPPINGS)
        with self.assertRaisesRegex(CircuitError, 'requires one power net'):
            bind_library(graph, mappings=MAPPINGS, cell_dir=self.cells)

    def test_legacy_csv_index_can_repeat_across_gate_types(self):
        path = self.root / 'my circuit.csv'
        path.write_text(
            'gate_kind,original_label,input1,input2,output_net,circuitverse_gate_index,depth\n'
            'AndGate,N,a,b,n,0,1\n'
            'OrGate,Y,n,b,y,0,2\n'
        )
        graph = load_csv(path)
        self.assertEqual(graph.name, 'my_circuit')
        self.assertEqual([i.name for i in graph.instances], ['xAndGate_0', 'xOrGate_0'])
        self.assertEqual([i.pins['Y'] for i in graph.instances], ['n', 'y'])
        self.assertEqual(graph.internal_nets, ('n',))
        self.assertEqual([p.name for p in graph.ports], ['a', 'b', 'y', 'VDD', 'GND'])

    def test_equivalent_csv_and_spice_produce_same_canonical_connectivity(self):
        path = self.root / 'pulse.csv'
        path.write_text('Xschem Instance,Gate Type,Logic Output,Input A,Input B,VDD,GND\nx1,Inverter,out,in,,VDD,GND\n')
        csv = load_csv(path)
        spice = parse_spice_graph('''*.title test
.subckt pulse in out VDD GND
*.ipin in
*.opin out
*.iopin VDD
*.iopin GND
x1 in out GND VDD Inverter
.ends
.subckt Inverter A Y GND VDD
.ends
.end
''', 'pulse')
        self.assertEqual(csv.instances[0].pins, spice.instances[0].pins)
        self.assertEqual(csv.power, spice.power)
        self.assertEqual([(p.name, p.net) for p in csv.ports], [(p.name, p.net) for p in spice.ports])

    def test_nets_are_case_insensitive_and_hierarchical_names_cannot_alias(self):
        graph = parse_spice_graph(SPICE.replace('xI pending', 'xI PENDING'), 'top', mappings=MAPPINGS)
        self.assertEqual(graph.instances[1].pins['IN'], 'xblock.pending')
        malformed = SPICE.replace('xblock result payload bias enable return branch',
                                  'xblock result xblock.pending bias enable return branch')
        with self.assertRaisesRegex(CircuitError, 'Ambiguous hierarchical net'):
            parse_spice_graph(malformed, 'top', mappings=MAPPINGS)

    def test_missing_xschem_symbol_and_unsafe_upload(self):
        if not shutil.which('xschem'):
            self.skipTest('Xschem is not installed')
        try:
            pdk_path()
        except CircuitError as exc:
            self.skipTest(str(exc))
        source = self.root / 'sch'
        source.mkdir()
        top = source / 'top.sch'
        top.write_text(INV_SCH.replace('sky130_stdcells/inv_1.sym', 'Missing.sym'))
        with self.assertRaisesRegex(CircuitError, 'Missing .sym dependency Missing.sym'):
            load_xschem(top, self.root / 'netlists')
        top.write_text(INV_SCH.replace('G {}', 'G {tcleval(fake)}'))
        with self.assertRaisesRegex(CircuitError, 'unsupported executable'):
            load_xschem(top, self.root / 'netlists')

    def test_standard_library_native_xschem_buses_and_csv_supply_ties(self):
        if not shutil.which('xschem'):
            self.skipTest('Xschem is not installed')
        try:
            installed = physical_library()
        except CircuitError as exc:
            self.skipTest(str(exc))
        if not (pdk_path() / 'libs.tech/xschem/sky130_stdcells/inv_1.sym').is_file():
            self.skipTest('SKY130 Xschem standard-cell symbols are unavailable')
        self.assertIn(installed.name, {library['name'] for library in discover_physical_libraries()})
        source = self.root / 'my source directory'
        source.mkdir()
        top = source / 'bus_inverter.sch'
        top.write_text(INV_SCH)
        graph = bind_library(load_xschem(top, self.root / 'my netlist directory'))
        self.assertEqual([i.pins['A'] for i in graph.instances], ['I[1]', 'I[0]'])
        self.assertEqual([i.pins['Y'] for i in graph.instances], ['O[1]', 'O[0]'])
        self.assertEqual(graph.power, {'power': 'VCC', 'ground': 'VSS'})
        definitions = spice_subcircuits(graph.reference.read_text())
        self.assertEqual(definitions['bus_inverter'].pins, ('I[1]', 'I[0]', 'O[1]', 'O[0]', 'VCC', 'VSS'))
        self.assertIn('sky130_fd_sc_hd__inv_1', definitions)

        path = self.root / 'example.csv'
        path.write_text('gate_type,output_net,input_1,input_2\nAndGate,Y,A,B\n')
        csv = bind_library(load_csv(path))
        self.assertEqual(csv.instances[0].physical_ties, {'VDD': ('VPB',), 'GND': ('VNB',)})
        ref = write_csv_reference(csv, self.root / 'csv.spice', library_spice=installed.spice)
        self.assertIn('x1 A B GND GND VDD VDD Y sky130_fd_sc_hd__and2_1', ref.read_text())

    def test_malformed_magic_port_and_process(self):
        with (self.cells / 'physical_inv.mag').open('a', encoding='utf-8') as stream:
            stream.write('port 999 n signal input\n')
        with self.assertRaisesRegex(CircuitError, 'Magic port without a label'):
            read_magic_cell(self.cells / 'physical_inv.mag')
        graph = parse_spice_graph(SPICE, 'top', mappings=MAPPINGS)
        magic_cell(self.cells / 'physical_inv.mag', [], technology='different')
        with self.assertRaisesRegex(CircuitError, 'uses Magic technology different'):
            bind_library(graph, mappings=MAPPINGS, cell_dir=self.cells)


if __name__ == '__main__':
    unittest.main()
