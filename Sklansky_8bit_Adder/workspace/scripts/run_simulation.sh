#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mode="${1:-quick}"
case "$mode" in
  quick) testbench=Sklansky_8bit_tb_quick; data=sklansky8_quick_transient.dat;;
  extension) testbench=Sklansky_8bit_extension_tb; data=sklansky8_ext1024_transient.dat;;
  full) testbench=Sklansky_8bit_tb_full; data=sklansky8_full65536_transient.dat;;
  *) echo "Usage: bash scripts/run_simulation.sh [quick|extension|full] [path/to/sky130.lib.spice]" >&2;exit 2;;
esac
command -v xschem >/dev/null || { echo 'ERROR: xschem not installed';exit 1; }
command -v ngspice >/dev/null || { echo 'ERROR: ngspice not installed';exit 1; }
python3 scripts/verify_workspace.py
python3 scripts/setup_sky130_symbols.py
if [[ -n "${2:-}" ]]; then python3 scripts/configure_models.py "$2";else python3 scripts/configure_models.py;fi
mkdir -p simulation_results
rm -f "simulation_results/$data"
if [[ "$mode" == full ]]; then
  echo 'WARNING: full transistor-level simulation covers 65,536 vectors; may require substantial runtime and disk space.'
fi
xschem -n -s -x -q -o "$ROOT/simulation_results" "sch/$testbench.sch" > simulation_results/xschem_netlist.log 2>&1 || { tail -n 80 simulation_results/xschem_netlist.log;exit 1; }
if grep -Eiq 'Symbol not found:|overlapped instance found:|Error: Net shorted:|Error: Instance pin shorted:|Error: undriven node:' simulation_results/xschem_netlist.log;then
  echo 'ERROR: Xschem netlisting problems:';grep -Ei 'Symbol not found:|overlapped instance found:|Error: Net shorted:|Error: Instance pin shorted:|Error: undriven node:' simulation_results/xschem_netlist.log | head -n 35;exit 1
fi
NETLIST="$ROOT/simulation_results/$testbench.spice"
[[ -s "$NETLIST" ]] || { echo 'ERROR: no SPICE netlist';tail -n 50 simulation_results/xschem_netlist.log;exit 1; }
cd simulation_results
ngspice -b "$NETLIST" > ngspice.log 2>&1 || { tail -n 70 ngspice.log;exit 1; }
if grep -Eiq 'Fatal error|tran simulation\(s\) aborted|Error: no such vector' ngspice.log;then
    tail -n 65 ngspice.log;exit 1
fi
[[ -s "$data" ]] || { echo 'ERROR: waveform missing';tail -n 60 ngspice.log;exit 1; }
python3 ../scripts/verify_waveforms.py "$data" --mode "$mode"
