#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mode="${1:-quick}"
case "$mode" in
 quick) testbench=Sklansky_16bit_tb_quick; data=sklansky16_quick_transient.dat;;
 extension) testbench=Sklansky_16bit_extension_tb; data=sklansky16_extension_transient.dat;;
 stress) testbench=Sklansky_16bit_tb_stress; data=sklansky16_stress_transient.dat;;
 extension-full) testbench=Sklansky_16bit_extension_tb_exhaustive; data=sklansky16_extension_full_transient.dat;;
 *) echo "Usage: bash scripts/run_simulation.sh [quick|extension|stress|extension-full] [path/to/sky130.lib.spice]" >&2; exit 2;;
esac
command -v xschem >/dev/null || { echo 'ERROR: xschem missing'; exit 1; }
command -v ngspice >/dev/null || { echo 'ERROR: ngspice missing'; exit 1; }
python3 scripts/verify_cv_logic.py
python3 scripts/verify_workspace.py
python3 scripts/setup_sky130_symbols.py
if [[ -n "${2:-}" ]];then python3 scripts/configure_models.py "$2";else python3 scripts/configure_models.py;fi
mkdir -p simulation_results
rm -f "simulation_results/$data"
if [[ "$mode" == extension-full ]]; then
  echo 'WARNING: 131072 transistor-level vectors may consume many hours and large disk space.'
fi
xschem -n -s -x -q -o "$ROOT/simulation_results" "sch/$testbench.sch" > simulation_results/xschem_netlist.log 2>&1 || { tail -n 100 simulation_results/xschem_netlist.log;exit 1; }
if grep -Eiq 'Symbol not found:|overlapped instance found:|Error: Net shorted:|Error: Instance pin shorted:|Error: undriven node:' simulation_results/xschem_netlist.log;then
 echo 'ERROR: Xschem netlisting problems'; grep -Ei 'Symbol not found:|overlapped instance found:|Error: Net shorted:|Error: Instance pin shorted:|Error: undriven node:' simulation_results/xschem_netlist.log | head -n 50;exit 1
fi
NETLIST="$ROOT/simulation_results/$testbench.spice"
[[ -s "$NETLIST" ]] || { echo 'ERROR: missing SPICE netlist';tail -n 60 simulation_results/xschem_netlist.log;exit 1; }
cd simulation_results
ngspice -b "$NETLIST" > ngspice.log 2>&1 || { tail -n 80 ngspice.log;exit 1; }
if grep -Eiq 'Fatal error|tran simulation\(s\) aborted|Error: no such vector' ngspice.log;then tail -n 80 ngspice.log;exit 1;fi
[[ -s "$data" ]] || { echo 'ERROR: waveform output missing';tail -n 70 ngspice.log;exit 1; }
python3 ../scripts/verify_waveforms.py "$data" --mode "$mode"
