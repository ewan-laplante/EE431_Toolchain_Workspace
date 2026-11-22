#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v xschem >/dev/null || { echo 'ERROR: xschem is not on PATH'; exit 1; }
command -v ngspice >/dev/null || { echo 'ERROR: ngspice is not on PATH'; exit 1; }
python3 scripts/verify_testbench_structure.py
python3 scripts/setup_sky130_symbols.py
python3 scripts/configure_models.py "${1:-}" 2>/dev/null || python3 scripts/configure_models.py
mkdir -p simulation_results
# Prevent a stale waveform from being mistaken for a successful run.
rm -f simulation_results/sklansky4_transient.dat
if ! xschem -n -s -x -q -o "$PWD/simulation_results" sch/Sklansky_4bit_tb.sch > simulation_results/xschem_netlist.log 2>&1; then
    tail -n 80 simulation_results/xschem_netlist.log
    exit 1
fi
if grep -Eiq 'Symbol not found:|overlapped instance found:|Error: Net shorted:|Error: Instance pin shorted:|Error: undriven node:' simulation_results/xschem_netlist.log; then
    echo 'ERROR: Xschem reported a schematic/connection problem:'
    grep -Ei 'Symbol not found:|overlapped instance found:|Error: Net shorted:|Error: Instance pin shorted:|Error: undriven node:' simulation_results/xschem_netlist.log | head -n 50
    echo 'See simulation_results/xschem_netlist.log for complete details.'
    exit 1
fi
NETLIST="$PWD/simulation_results/Sklansky_4bit_tb.spice"
if [ ! -s "$NETLIST" ]; then
    echo 'ERROR: Xschem did not write the expected SPICE netlist.'
    tail -n 60 simulation_results/xschem_netlist.log
    exit 1
fi
cd simulation_results
if ! ngspice -b "$NETLIST" > ngspice.log 2>&1; then
    tail -n 75 ngspice.log
    exit 1
fi
if grep -Eiq 'Fatal error|tran simulation\(s\) aborted|Error: no such vector' ngspice.log; then
    echo 'ERROR: ngspice reported a simulation failure.'
    tail -n 75 ngspice.log
    exit 1
fi
if [ ! -s sklansky4_transient.dat ]; then
    echo 'ERROR: no waveform file was generated; see simulation_results/ngspice.log'
    tail -n 65 ngspice.log
    exit 1
fi
python3 ../scripts/verify_waveforms.py sklansky4_transient.dat
