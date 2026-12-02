# Sklansky8 geometry-directed checkpoint recovery patch

This archive updates only `magic/router/route_8bit.py` and adds the offline unit test `magic/router/test_conflict_recovery.py`.

## Findings from user-supplied checkpoint

Run `eight_20261202_042729_g6m4_general` has 22 successfully committed internal nets and is blocked at `P5_4` with `attempted: 0` and `existing_wire: 1290`.

A read-only replay of the exact router candidate shapes against saved checkpoints, including its future-terminal guard, found:

- After 17 routed nets: 119 M2/M3 candidates, 129 M4 candidates pass static filtering.
- After route 18 (`P7_4`): 0 M2/M3 candidates, 129 M4 candidates pass static filtering.
- After route 19 (`P7_6`): 0 M2/M3 candidates, 129 M4 candidates pass static filtering.
- After route 20 (`G6`): 0 candidates on either strategy pass static filtering.

These are geometric-screening counts, NOT verified DRC or electrical results.

## New behavior

When `--auto-recover --conflict-recover` are BOTH set, and a net fails, recovery examines actual saved earlier `internal_N_net.mag` checkpoints within `--rewind-depth`. It finds the most recent checkpoint with any geometrically available ordinary M2/M3 route; failing that, the most recent checkpoint allowing M4. It logs its choice before invoking the existing **audited** checkpoint restore. The blocked net becomes the next priority. A checkpoint is never accepted solely on geometric screening; the original full Magic DRC and extracted connectivity audits remain mandatory. Recoveries are bounded by `--max-recoveries` (including earlier recoveries in the copied state). If no usable prior checkpoint is found in the search window, routing STOPS without rewinding.

This is not full maze routing. Replayed nets may still block one another, and a geometrically open route may fail Magic DRC or connectivity checks. The completed 8-bit layout has NOT yet passed DRC/LVS.

## Prerequisites

Run commands from `Sklansky_8bit_Adder/workspace/` inside the existing EE431 Docker environment. The current `magic/router/route_8bit.py` must match SHA-256:

```
13dfceb997dc8e39d0d2c4e7d40e70c7025393a57481320953748dbcc40be0f5
```

If it differs, do not overwrite it blindly; inspect the differences first.

## Install and run

```
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_8bit_Adder/workspace
sha256sum magic/router/route_8bit.py
cp magic/router/route_8bit.py magic/router/route_8bit.py.before_conflict_recovery
unzip -o Sklansky8_Conflict_Recover_Patch.zip
python3 -m compileall -q magic/router
python3 -m unittest discover -s magic/router -p 'test_conflict_recovery.py' -v
SRC=magic/verification/runs/eight_20261202_042729_g6m4_general
DST=magic/verification/runs/eight_20261202_042729_g6m4_conflict
[ -d "$SRC" ] && [ ! -e "$DST" ] || exit 1
cp -a "$SRC" "$DST"
set -o pipefail
python3 magic/router/route_8bit.py --run "$DST" --auto-recover --conflict-recover --max-recoveries 6 --rewind-depth 12 --max-signal-attempts 70 --max-io-attempts 90 --max-power-attempts 21 2>&1 | tee sklansky8_conflict_recovery.log
```

For the provided checkpoint, the offline planner chooses a rewind from 22 routes to **17** routes to give `P5_4` a chance on M2/M3 ahead of the obstructing later connections. The runtime will force a fresh Magic DRC and extraction audit before accepting the restored state or any new route. Backups and original run remain unchanged.

If all signal, I/O, and power routing completes, run the project verification pipeline against `$DST` to perform final Netgen LVS.
