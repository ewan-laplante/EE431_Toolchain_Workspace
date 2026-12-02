# 16-bit Sklansky physical-design handoff (experimental)

The original 16-bit project contains the complete Xschem schematic and a corrected **75-gate Bits 8–15 extension**. This folder adapts the 8-bit **54-gate** routed baseline to the 16-bit circuit. Total: **129 custom logic gates**.

**What has actually been verified in this package:** all 75 extension gates match their Xschem output and both inputs, the full reference netlist has 51 top-level ports, the combined gate graph has 129 gates with 45 previously routed lower-net connections and **67 remaining driven connections** (including cross-block `G7_0`). The static physical source files compile. The copied 8-bit layout is verified at import time from the actual 8-bit Docker workspace. **No 16-bit Magic DRC, extraction, or Netgen LVS has been run here. This 16-bit P&R code is a first port and may need physical routing/debugging.**

## 1. Install the workspace

On the EE431 Docker filesystem:

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace
unzip -n Sklansky16_PnR_Handoff.zip
cd Sklansky_16bit_Adder/workspace
```

> `-n` avoids overwriting files already present. If this workspace exists and needs updating, **merge deliberately** rather than replacing schematics or layouts blindly. The ZIP contains no real 8-bit completed layout, because that file was not in the uploaded 16-bit archive. The importer below copies it from your existing, verified 8-bit workspace.

## 2. Import the real verified 8-bit baseline

```bash
python3 magic/pnr16/import_verified_8bit.py
```

The importer requires final **zero DRC and unique LVS evidence** from the existing 8-bit run `eight_20261202_042729_vdd_fullanchors` (or `--verified-run /path/to/run`) and copies:

- `magic/blocks/lower8/Sklansky_8bit_Combined.mag`, the verified 54-gate routed layout
- Six exact gate masters (`AND`, `OR`, `XOR`, `NAND`, `NOR`, `inverter`)
- Original verified `placement_map.csv`, DRC log, LVS report, SHA256 provenance
- A snapshot of the current working 8-bit router into `magic/pnr16/reference_8bit_router/`

It **does not modify the original 8-bit workspace** and refuses to silently replace a different previously imported macro. If the verified 8-bit run has moved, pass `--verified-run` and/or `--eight-workspace`.

## 3. Preflight and a placement-only run

```bash
python3 magic/pnr16/pipeline_16bit.py --preflight
python3 magic/pnr16/place_16bit.py --output magic/verification/runs/sixteen_placement_trial
```

The placer preserves all 54 original physical gate placements (and all their routing), removes the **top-level port export only** for `G7_0` and `P7_0`, and places the new 75 gates to the right of the verified 8-bit metal geometry using the supplied 16-bit Xschem/CSV mapping. The old labels and conductors are NOT removed. After Magic placement it forces a full-layout `drc(full)` check; only zero DRC sets `PLACED_129_DRC_0`. The 16-bit design now has an intermediate **internal** `G7_0` connection that will be routed toward the extension.

## 4. First full place, route, DRC, LVS attempt

```bash
set -o pipefail
python3 magic/pnr16/pipeline_16bit.py 2>&1 | tee sklansky16_first_attempt.log
```

Stages: fresh original Xschem subcircuit SPICE reference -> 129-gate placement -> route **67 internal driven nets** -> add **25 upper I/O ports** (16 inputs, 8 sums and Cout) -> power-bus handoff -> route **150 new VDD/GND taps** -> independent full Magic DRC -> extracted SPICE -> Netgen LVS against `Sklansky_16bit_custom_SKY130`.

This is an **experimental 16-bit extension** of the working 8-bit heuristics, A* maze power fallback, checkpoint rewind and terminal-access checks. The new power rails are placed at x=4000um/y=2000um (VDD M4) and x=6800um/y=2200um (GND M5). The router **must reject** bad candidates; a successful 8-bit design does *not* guarantee this new rail topology is feasible. On a failure, inspect `magic/verification/runs/sixteen_*/` logs and state, then fix the general algorithm based on actual Magic diagnostics.

A failing stage exits nonzero and does not claim DRC/LVS success. Every accepted signal/power candidate must pass full Magic DRC and extracted connectivity. Final success additionally requires a **unique independent Netgen LVS match**.

To resume an incomplete run (use the actual run path printed):

```bash
python3 magic/pnr16/pipeline_16bit.py --resume magic/verification/runs/sixteen_YYYYMMDD_HHMMSS
```

## 5. Open staged/finished layout

```bash
cd magic/verification/runs/sixteen_placement_trial
magic -rcfile /usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc Sklansky_16bit_Combined
```

In Magic Tcl console: `select top cell`, `expand`, `view`, then `drc style drc(full)`, `box values -500um -200um 8200um 2900um`, `drc check`, `drc catchup`, `puts "FULL_DRC=[drc list count total]"`.

**Do not use the 16-bit layout for tape-out or claim LVS before the final independent verification succeeds.**
