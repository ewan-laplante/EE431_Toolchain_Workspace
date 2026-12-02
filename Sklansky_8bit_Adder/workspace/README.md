# SKY130 Sklansky8 long-net overpass / collision-audit patch

Version: 2026-12-02. Intended base: route_8bit.py SHA256
`1ccea4da0e51711f64b7b036d681ff1deed26d0624e2b08838dbf71e75995341`,
shared.py SHA256
`18667225fcab8c929f2e717c5266e5c724cefb370d596d52c45e005e7e2eacf2`.

Root-cause evidence from the supplied checkpoint:

- The 24-net checkpoint failed routing `P3_0` after 70 Magic attempts.
  Extracted-connectivity reports showed shorts with `P5_4`, `P7_4`,
  and in one trial even VDD.
- The old router bypassed M2/M3 static-collision checks for `P3_0`
  and `G3_0`. This allowed long, obviously crossed M2 candidates to
  consume the attempt budget and fail extraction.
- Geometric inspection of the supplied 24-net checkpoint finds a
  collision-free (same-layer only, 0.30um clearance) M5 candidate for
  `P3_0` at trunk X=1130um and `G3_0` at X=1460um.
- This uses a conservative M2->M3->M4->M5 via stack at each terminal.
  Magic must confirm DRC and extracted connectivity. The
  geometry-only test does NOT establish physical legality.

Patch changes:

1. Adds `shared.route_m5_overpass` using Via4 and Metal5.
2. Adds `shared.static_overlap_with_terminal_access`: it filters same-layer
   collisions, but permits a *terminal-centered M2 pad* to overlap the
   conductor already there. That exemption does not apply to long route
   segments or to M3/M4/M5, and Magic extraction still rejects shorts.
3. Removes the unconditional P3_0/G3_0 collision bypass.
4. Selects M5 first for long horizontal spans (>=1400um, for this
   design's 100 coordinate units per micrometer). Other nets retain
   the M2/M3 -> M4 ordering, with M5 as a third fallback.
5. Includes M5 in geometry-guided checkpoint recovery.
6. Retains the existing full-layout Magic DRC and electrical extraction
   audit before every candidate is accepted. Final 8-bit LVS is still
   required. This patch does not claim a completed route.

Install from `Sklansky_8bit_Adder/workspace/` AFTER making a backup:

```bash
sha256sum magic/router/route_8bit.py magic/router/shared.py
cp magic/router/route_8bit.py magic/router/route_8bit.py.before_m5
cp magic/router/shared.py magic/router/shared.py.before_m5
unzip -o Sklansky8_M5_LongNet_Patch.zip
python3 -m compileall -q magic/router
python3 -m unittest discover -s magic/router -p 'test_*.py' -v
```

Prefer testing on a COPY of the 24-net run, never on the original:

```bash
SRC=magic/verification/runs/eight_20261202_042729_g6m4_conflict
DST=magic/verification/runs/eight_20261202_042729_g6m4_conflict_m5
cp -a "$SRC" "$DST"
set -o pipefail
python3 magic/router/route_8bit.py --run "$DST" \
  --max-signal-attempts 70 --max-io-attempts 90 --max-power-attempts 21 \
  2>&1 | tee sklansky8_m5_longnet.log
```

If the route fails, `routing_progress.json` and the candidate `.log`
files in the copied run are authoritative. DO NOT replace a previously
accepted checkpoint or assert LVS success without full validation.

Offline evidence: 16 pre-existing/new Python tests passed and actual
24-net geometry was replayed through the prefilters. No installed Magic
or sky130A PDK was available in the patch-building environment.
