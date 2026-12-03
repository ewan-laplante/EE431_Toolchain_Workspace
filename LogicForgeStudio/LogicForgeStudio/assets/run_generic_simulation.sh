#!/usr/bin/env bash
# Run a complete simulation, or only one step of the existing workspace flow.
# Examples:
#   bash scripts/run_simulation.sh quick             # netlist + simulate + verify
#   bash scripts/run_simulation.sh quick netlist     # regenerate SPICE only
#   bash scripts/run_simulation.sh quick simulate    # use existing SPICE, do not netlist
#   bash scripts/run_simulation.sh quick verify      # use saved waveform, no tools needed
# Optional explicit PDK model: bash scripts/run_simulation.sh quick netlist /path/models.lib.spice
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mode="${1:-quick}"
stage="${2:-all}"
model_file="${3:-}"
# Preserve backwards compatibility with v1: second argument was a PDK model path.
if [[ "$stage" != all && "$stage" != netlist && "$stage" != simulate && "$stage" != verify ]];then
    model_file="$stage";stage=all
fi
mapfile -t fields < <(python3 - "$mode" <<'PY'
import json,sys
try:
    m=json.load(open('docs/sim_modes.json'))
except (FileNotFoundError,ValueError) as exc:
    sys.exit('Missing/invalid docs/sim_modes.json: '+str(exc))
if sys.argv[1] not in m:
    sys.exit('No testbench for mode '+sys.argv[1]+'; available: '+', '.join(m))
print(m[sys.argv[1]]['testbench'])
print(m[sys.argv[1]]['waveform'])
print(m[sys.argv[1]]['cases'])
PY
)
if (( ${#fields[@]} != 3 ));then echo 'ERROR: missing mode metadata';exit 2;fi
bench="${fields[0]}";wave="${fields[1]}";count="${fields[2]}"
mkdir -p simulation_results
if [[ "$stage" == verify ]];then
    [[ -s "simulation_results/$wave" ]] || { echo "ERROR: waveform absent: simulation_results/$wave";exit 1; }
    python3 scripts/verify_waveforms.py "simulation_results/$wave" --mode "$mode"
    exit 0
fi
if [[ "$stage" == all || "$stage" == netlist ]];then
    python3 scripts/verify_workspace.py
    python3 scripts/setup_libraries.py
    if [[ -n "$model_file" ]];then python3 scripts/configure_models.py "$model_file";else python3 scripts/configure_models.py;fi
    command -v xschem >/dev/null || { echo 'ERROR: xschem not installed';exit 1; }
    xschem -n -s -x -q -o "$ROOT/simulation_results" "sch/${bench}.sch" > simulation_results/xschem_netlist.log 2>&1 || { tail -n 80 simulation_results/xschem_netlist.log;exit 1; }
    if grep -Eiq 'Symbol not found:|overlapped instance found:|Error: Net shorted:|Error: Instance pin shorted:|Error: undriven node:' simulation_results/xschem_netlist.log;then
        echo 'ERROR: Xschem diagnostics:'
        grep -Ei 'Symbol not found:|overlapped instance found:|Error: Net shorted:|Error: Instance pin shorted:|Error: undriven node:' simulation_results/xschem_netlist.log | head -n 60
        exit 1
    fi
    [[ -s "simulation_results/${bench}.spice" ]] || { echo 'ERROR: Xschem did not create a SPICE netlist';exit 1; }
    if [[ "$stage" == netlist ]];then echo "Netlist ready: simulation_results/${bench}.spice";exit 0;fi
fi
# simulate mode deliberately never overwrites an existing netlist.
if [[ "$stage" == all || "$stage" == simulate ]];then
    command -v ngspice >/dev/null || { echo 'ERROR: ngspice not installed';exit 1; }
    netlist="$ROOT/simulation_results/${bench}.spice"
    [[ -s "$netlist" ]] || { echo "ERROR: SPICE netlist missing: $netlist. Run stage netlist first.";exit 1; }
    if (( count > 5000 ));then echo "WARNING: $count transistor-level vectors may be expensive.";fi
    rm -f "simulation_results/$wave"
    ( cd simulation_results && ngspice -b "$netlist" > ngspice.log 2>&1 ) || { tail -n 100 simulation_results/ngspice.log;exit 1; }
    if grep -Eiq 'Fatal error|tran simulation\(s\) aborted|Error: no such vector' simulation_results/ngspice.log;then
        tail -n 100 simulation_results/ngspice.log;exit 1
    fi
    [[ -s "simulation_results/$wave" ]] || { echo 'ERROR: no waveform produced';tail -n 100 simulation_results/ngspice.log;exit 1; }
    if [[ "$stage" == simulate ]];then echo "Waveform ready: simulation_results/$wave. Run stage verify when ready.";exit 0;fi
fi
python3 scripts/verify_waveforms.py "simulation_results/$wave" --mode "$mode"
