# Staged M4-to-M5 Power-Tap Patch

## Why

At 9 completed upper power connections, `U_n_AND_04/GND` fails extracted-connectivity checks because a direct Metal5 power tap crosses a previously routed `G3_0` Metal5 signal at y≈742–744 µm.

## What changes

Only `magic/router/route_8bit.py` is replaced. The patch retains the old modes and adds `m5_late` mode, where the gate supply escapes vertically on Metal4 before using Via4 at a higher Y and continuing along Metal5. It interleaves attempts across routing strategies so `--max-power-attempts 21` doesn't exhaust its budget on only one mode.

`magic/router/test_power_staged.py` is added. The existing DRC + extraction checks remain unchanged. The source layout is not modified by installation.

## Installation (from 8-bit workspace)

```bash
unzip -o Sklansky8_Power_Staged_M5_Patch.zip
python3 apply_staged_m5_power_patch.py
python3 -m compileall -q magic/router
PYTHONPATH=magic/router python3 -m unittest -v magic/router/test_power_staged.py
```

The installer refuses to modify a router whose hash differs from the one reviewed.

## Resume safely

```bash
SRC=magic/verification/runs/eight_20261202_042729_power_m5
DST=magic/verification/runs/eight_20261202_042729_power_staged

test -d "$SRC" && test ! -e "$DST" && cp -a "$SRC" "$DST"

set -o pipefail
python3 magic/router/route_8bit.py \
    --run "$DST" \
    --max-signal-attempts 70 \
    --max-io-attempts 90 \
    --max-power-attempts 21 \
    2>&1 | tee sklansky8_power_staged.log
```

The router should first attempt `U_n_AND_04/GND` (10/64). A successful candidate must print `PASS DRC 0 + full supply connectivity` before progress is committed. The patch has not been physically verified in Magic, so the candidate may still fail for other reasons.

Do not run final LVS until all 64 upper power taps succeed. When the router finishes, use `python3 magic/verification/pipeline.py --resume "$DST"` for final full 8-bit DRC/LVS.
