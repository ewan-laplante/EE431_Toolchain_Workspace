# Sklansky8 — optional Metal3/4/5 A* power-routing fallback

This patch is based **exactly** on the prior `Sklansky8_Power_Detour_Patch.zip` router, SHA-256:

`de75ffe07c9b12664dba1771af12e567f5ad1a33f15cca88ca8a5c10a1afd2bb`

It modifies `magic/router/route_8bit.py` and adds `magic/router/power_maze.py` and tests. It does not alter `.mag` files, schematic files, or stored checkpoints.

## What it does

* Preserves the earlier, successfully used fixed-path power plans.
* Tries **four** existing candidates first.
* If those fail and `--power-maze` is selected, searches a bounded, sparse 5-um rectilinear grid on Metal3, Metal4 and Metal5 using A*.
* Can escape from a Metal1 supply pin through Metal2 to **Metal3**, travel away from an obstruction, then change to Metal4 through Via3 and to Metal5 through Via4. This is important where the gate's Metal4 pin location is already crossed by a signal.
* Screens all proposed segments and Via3/Via4 pads against the **current** saved layout's respective metal layers, with clearance. Only known existing same-net supply buses are exempted as destinations.
* Searches different legal source-pin anchors before generating alternative paths for a single anchor. Search is bounded to avoid unbounded runtime or memory.
* Every attempted proposal still goes through the unchanged Magic full-DRC and extracted connectivity/port audit before it can be committed. The helper itself NEVER accepts routes or declares LVS success.
* Remaining attempt budget returns to the original candidate generator if no maze route passes.

Limits: the planner reads committed *top-level* wire geometry for screening; it does not implement full hierarchical obstacle expansion, foundry signoff, detailed track assignment, global routing, or selective rip-up. Its paths may fail Magic DRC, electrical extraction, or final LVS. Long-distance VDD routing may still favor the legacy router; the tested historic example is a GND tap. The latest 15-tap checkpoint was not part of the uploaded archives, so its physical route has NOT been verified offline.

## Installation

Run **inside the 8-bit `workspace/` directory**, with this ZIP copied there:

```bash
unzip -o Sklansky8_Power_Maze_Fallback_Patch.zip
python3 apply_power_maze_fix.py
python3 -m compileall -q magic/router
PYTHONPATH=magic/router python3 -m unittest discover -s magic/router -p 'test_*.py' -v
```

The installer refuses unexpected router SHA-256 versions, makes a timestamped backup, and does not modify layouts or checkpoints.

## Resume from your existing power detour checkpoint

Your previous screenshot had already routed 15/64 power taps and stopped at `U_P7_6/GND` (16/64). Copy that checkpoint before testing:

```bash
SRC=magic/verification/runs/eight_20261202_042729_power_detour
DST=magic/verification/runs/eight_20261202_042729_power_maze
if [ ! -d "$SRC" ] || [ -e "$DST" ]; then
  echo "ERROR: source missing or destination already exists" >&2
else
  cp -a "$SRC" "$DST"
fi
```

Then **only if the copy succeeded**:

```bash
set -o pipefail
python3 magic/router/route_8bit.py \
  --run "$DST" \
  --power-maze \
  --max-signal-attempts 70 \
  --max-io-attempts 90 \
  --max-power-attempts 28 \
  2>&1 | tee sklansky8_power_maze.log
```

If the router stops, examine `"$DST/routing_progress.json"`. `"attempts"` and `"failed"` record Magic DRC and extracted connectivity results. No candidate is accepted solely on the basis of maze screening.

**Only after all 64 power taps are committed**, run final verification against the Xschem reference:

```bash
python3 magic/verification/pipeline.py --resume "$DST"
```

## Local tests and evidence

* Python syntax checks and all bundled router unit tests passed in the patch development environment.
* On the **earlier uploaded nine-tap checkpoint** (`Power_Routing_Stage2_Debug.tar.gz`), the A* search found a geometrically clear Metal3 escape followed by Via3/Via4 transitions for `U_P7_6/GND`, which the old Metal4-first route could not find. This is not a Magic DRC or LVS result.
* Magic and the installed SKY130 PDK are unavailable in the patch development environment; the target Docker runtime must provide both.
