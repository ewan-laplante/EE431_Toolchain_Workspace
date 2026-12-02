# Sklansky8: VDD maze landing recognition (geometry-only patch)

## What this fixes

The existing 18-power-tap checkpoint fails at `U_P7_4/VDD` (19/64).  Its
last non-maze candidate produces SKY130 `met4.2` spacing errors because a
Via3/Metal4 landing near the pin is only 0.16um from a pre-existing Metal4
wire, where at least 0.30um is required.

The A* power maze already supports moving sideways along Metal3 before using
Via3. However, its obstacle index was treating Magic's **fragmented VDD
Metal4 landing conductor** as an obstacle, making the destination unreachable.

This patch changes **only** `magic/router/power_maze.py` so the maze indexes
Metal4 shapes that form a physically connected component rooted at the
established 1200um, 910um VDD landing as same-supply geometry. Unconnected
nearby Metal4 shapes are still obstacles. The earlier power-routing modes,
all existing checkpoints, full Magic DRC, extraction and final LVS remain
unchanged.

An offline check of the uploaded **18-tap** checkpoint found an A* path whose
source escapes on Metal3 to a clear Via3 site before changing to Metal4.
This is only a geometrically screened proposal, not a physical DRC/LVS pass.

## Install (inside the 8-bit workspace)

1. Copy `Sklansky8_VDD_Maze_Landing_Patch.zip` into `workspace/`.
2. `unzip -o Sklansky8_VDD_Maze_Landing_Patch.zip`
3. `python3 apply_vdd_maze_fix.py`
4. `python3 -m compileall -q magic/router`
5. `PYTHONPATH=magic/router python3 -m unittest -v magic/router/test_power_vdd_landing.py`

The installer checks the original source SHA-256 and backs it up; it refuses
unrecognized versions instead of overwriting them.

## Resume from a protected copy

```bash
SRC=magic/verification/runs/eight_20261202_042729_power_maze
DST=magic/verification/runs/eight_20261202_042729_power_maze_vddfix
if [ ! -d "$SRC" ] || [ -e "$DST" ]; then echo "Missing source or destination exists"; exit 1; fi
cp -a "$SRC" "$DST"
set -o pipefail
python3 magic/router/route_8bit.py --run "$DST" --power-maze \
    --max-signal-attempts 70 --max-io-attempts 90 --max-power-attempts 28 \
    2>&1 | tee sklansky8_vdd_maze_resume.log
```

Expected start: `ROUTE SUPPLY U_P7_4/VDD (19/64)`.
The next Magic result decides whether the proposed route is accepted. If it
fails, inspect `routing_progress.json` in the copied run; do **not** claim
DRC or LVS success based on the offline tests.
