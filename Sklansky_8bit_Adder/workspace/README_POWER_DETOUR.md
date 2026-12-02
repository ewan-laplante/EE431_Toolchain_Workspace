# Geometry-aware power detour patch — 8-bit Sklansky

This patch adds a **general**, dynamically screened lateral Metal4 → Metal5
escape to `magic/router/route_8bit.py`. It is intended to address power
routes that have obstacles on both M4 and M5 near a supply terminal.

## Evidence and limitations

- Based on the user-provided failed `U_n_AND_06/GND` audit: 21 candidates,
  shorts to G6 and/or G3_0.
- Against the **earlier nine-tap checkpoint** (not the latest thirteen-tap
  checkpoint), a roughly 140–170 µm Metal4 lateral escape followed by a
  vertical Metal5 tap is free of same-layer intersections at the stored
  top-level geometry level. The tool does not hardcode those numbers; it
  searches +/-5..250 µm from each available anchor and uses the current
  layout to decide which paths to try.
- The prefilter is conservative and checks only top-level Metal4/Metal5
  geometry; it is **not** DRC or electrical proof. Committed candidates still
  require independent forced Magic DRC and extracted electrical connectivity.
- The router may still fail due to underlying cell geometry, via spacing,
  physical congestion, or limitations of a single-bend route. It will not
  declare success on a failing candidate.
- No Magic or Sky130 PDK was available for offline full physical verification.

## Install

Copy ZIP into 8-bit `workspace/`, then:

```bash
unzip -o Sklansky8_Power_Detour_Patch.zip
python3 apply_power_detour_fix.py
python3 -m compileall -q magic/router
PYTHONPATH=magic/router python3 -m unittest -v test_power_detour
```

The installer refuses to patch an unexpected source hash and leaves the
user's layout and routing checkpoints unchanged. It also makes a timestamped
backup of `route_8bit.py`.

## Resume from isolated copy

```bash
SRC=magic/verification/runs/eight_20261202_042729_power_staged
DST=magic/verification/runs/eight_20261202_042729_power_detour

test -d "$SRC" && test ! -e "$DST" && cp -a "$SRC" "$DST"
set -o pipefail
python3 magic/router/route_8bit.py --run "$DST" \
  --max-signal-attempts 70 --max-io-attempts 90 --max-power-attempts 21 \
  2>&1 | tee sklansky8_power_detour.log
```

Expected next attempt: `ROUTE SUPPLY U_n_AND_06/GND (14/64)`.
Do not report full success until all 64 supply taps and independent final DRC
and Netgen LVS pass. Keep earlier checkpoints as backups.
