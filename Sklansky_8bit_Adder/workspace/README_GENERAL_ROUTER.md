# Sklansky 8-bit router: terminal-access guard and bounded recovery

This archive contains an updated `magic/router/route_8bit.py` and a new
`magic/router/test_general_router.py`. It is based on the previously delivered
Metal4 fallback router (`Sklansky8_G54_M4_Overpass_Patch.zip`). It deliberately
removes the one-off `G6`-only override used in the later experiment.

**What changes**

- Routes can no longer place new Metal2 or Metal3 shapes across the reserved
  escape area of a **different, not-yet-routed internal net or upper I/O**.
- M2/M3 routing and the preexisting M4 fallback are both considered; the
  built-in `static_overlap` check and full Magic DRC/extracted connectivity
  checks remain required for every accepted candidate.
- If enabled, a blocked internal signal can trigger **bounded recovery**:
  archive current `.mag` and routing state, independently audit the chosen
  earlier checkpoint, rewind, prioritize the failed net on replay, and
  preserve an audit record in `recovery_archives/`.
- The blocked route's JSON failure details now show how many proposed paths
  collided with existing metal vs reserved future terminals.

**Limitations**

- Not a general negotiated-congestion autorouter or arbitrary maze router.
  Trunk candidates and Metal4 overpass still have geometric limitations.
- Magic, SKY130 PDK and Netgen are NOT installed in the patch-authoring
  environment. Unit tests and static geometry checks passed, but successful
  physical DRC/LVS **has not been demonstrated** for this patch.
- `--auto-recover` is explicitly opt-in. Default limit is two rewinds; default
  depth is eight committed internal routes. If attempts are exhausted, the
  router stops and does not declare LVS success.
- Automatic rewind is restricted to the internal-signal stage. It does not
  delete or reroute your original verified 4-bit lower block.

## Install from 8-bit `workspace/`

```bash
cp magic/router/route_8bit.py magic/router/route_8bit.py.before_general
# Check current shared.py still contains the Metal4 function:
grep -n '^def route_m4_overpass' magic/router/shared.py
unzip -o Sklansky8_General_Router_Patch.zip 'magic/router/*.py'
python3 -m compileall -q magic/router
python3 -m unittest discover -s magic/router -p 'test_general_router.py' -v
```

## Resume from your last known 24-net state, without modifying it

```bash
SRC=magic/verification/runs/eight_20261202_042729_g6m4
DST=magic/verification/runs/eight_20261202_042729_g6m4_general

test -d "$SRC" || { echo "Missing source run: $SRC"; exit 1; }
test ! -e "$DST" || { echo "Refusing to overwrite existing run: $DST"; exit 1; }
cp -a "$SRC" "$DST"

set -o pipefail
python3 magic/router/route_8bit.py \
  --run "$DST" \
  --auto-recover --max-recoveries 2 --rewind-depth 8 \
  --max-signal-attempts 70 --max-io-attempts 90 --max-power-attempts 21 \
  2>&1 | tee sklansky8_general_routing.log
```

The router first audits the copied checkpoint. If `P6` is still blocked at
25/28, it can rewind and prioritize `P6`; every replayed route must again pass
fresh Magic DRC and extracted electrical checks. **Do not run the pipeline on
this copy unless the router reports full routing success.**

After successful routing, perform final independent DRC and full 8-bit LVS:

```bash
python3 magic/verification/pipeline.py --resume "$DST" \
  2>&1 | tee sklansky8_general_full_lvs.log
```

If routing stops, inspect `"$DST/routing_progress.json"` and the
`"$DST"/sig_*.magic.log` logs. The `screened` object identifies candidates
rejected geometrically. The original `$SRC` run is unaffected. A rewind
creates a `recovery_archives/rewind_NN/` archive inside the copied run.

## Testing in the toolchain

Run `--help` for all switches. The full pipeline is responsible for final
Netgen LVS; the router's interim extracted checks are NOT an LVS pass.
