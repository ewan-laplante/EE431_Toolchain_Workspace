# 8-bit Sklansky - Metal5 power-tap alternative

This is a **source-code patch**, not a certified Magic or Netgen result.

Analyzed checkpoint: `eight_20261202_042729_s4fixed`, 28/28 internal routes, 14/14 IO, GND failure at U_G4/GND.

Confirmed geometric mechanism:
- Existing Metal4 G6 segment: (176960,63810,177040,74701) in stored .mag coordinates.
- Direct GND Metal4 wire from U_G4 at (141650,73700) to x=385000 intersects G6 around (177000,73700).
- The higher-layer GND option adds a Via4 stack at the supply terminal and goes straight to the existing Metal5 ground bus, avoiding that Metal4 crossing.
- Its only preexisting Metal5 overlaps in the offline check are the desired ground bus at y=93500; the candidate is **not yet Magic DRC-verified**.

Changes in `route_8bit.py`:
- `build_power_tap`: adds `mode='m5'` and an optional sideways track offset. The older M4 route remains available.
- `try_power`: tries GND on Metal5 before M4; VDD initially stays on Metal4, with an M5 alternative. Uses alternate pin anchor and track locations, limited by `--max-power-attempts`.
- No DRC or extraction validation is disabled, no hardware layouts modified by installation.

Installation from the 8-bit workspace:

    unzip -o Sklansky8_Power_M5_Recovery_Patch.zip
    python3 apply_power_m5_fix.py
    python3 -m compileall -q magic/router
    python3 -m unittest discover -s magic/router -p 'test_power_m5.py' -v

This installer requires a matching source file SHA-256, makes a timestamped backup, and aborts safely if code differs.

Resume from a separate copy of the failed checkpoint:

    SRC=magic/verification/runs/eight_20261202_042729_s4fixed
    DST=magic/verification/runs/eight_20261202_042729_power_m5
    test -d "$SRC" && test ! -e "$DST" && cp -a "$SRC" "$DST"
    set -o pipefail
    python3 magic/router/route_8bit.py --run "$DST" --max-signal-attempts 70 --max-io-attempts 90 --max-power-attempts 21 2>&1 | tee sklansky8_power_m5.log

The first new route should be `U_G4/GND`. Treat its 'PASS DRC 0 + full supply connectivity' as validation. If the process stops, examine `$DST/routing_progress.json` before changing geometry. All 64 taps and final LVS are still required.
