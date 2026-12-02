# 4-bit Sklansky — incremental Magic signal routing

Terminal-only experiment, **separate from LogicForge Studio**. The package uses
**your actual** 22-gate `Sklansky_4bit_Placed.mag`, six SKY130 cell layouts
(including the corrected NAND and OR), `placement_map.csv`, and 25-net Magic
routing table. The gate names are the CircuitVerse-derived instance names.

## Exactly what this can and cannot verify

The initial single-net `G0` was DRC-clean after reopening the saved `.mag` and
extracted three connected pins. This version builds on that experiment: it
tries additional **internally driven** nets one at a time, using horizontal
Metal2 branches, vertical Metal3 trunks, candidate trunk offsets and branch
jogs. It screens same-layer metal conflicts, then independently opens each
candidate layout in Magic to run full DRC and SPICE extraction. A candidate
is **only committed** if all intended terminals are on the same extracted
node, no distinct logical signal nets are unintentionally joined, and none
of the checked signals shorts into extracted VDD/GND nodes. Each accepted
stage gets its own saved checkpoint. A rejected candidate never changes the
last accepted checkpoint.

This is **not a guaranteed detailed router** or a general-purpose SKY130
place-and-route system. Some nets may remain unrouteable with the available
channel/offset search. Never treat a `DRC 0` alone as an LVS result.

**Scope**: 17 internally driven multi-terminal nets out of 25 multi-terminal
signal nets. The other 8 are shared primary operand inputs, and they need
proper top-level input ports. The four sum outputs and the final group
generate output also require top-level ports. **Power and ground are NOT
routed. Whole-adder LVS is NOT run.** In particular, the custom `XOR.mag`
has `VDD`/`GND` labels on `space`; these are not safe power-access points.

## Installation

On Ubuntu (host, NOT Docker), copy `Sklansky4IncrementalRouter.zip` into:

```
~/code/EE431/EE431_Toolchain/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation/
```

Then in your **EE431 Docker** terminal:

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation
unzip -n Sklansky4IncrementalRouter.zip
cd Sklansky4IncrementalRouter
```

## 1. Inspect what will be routed — no Magic run

```bash
bash run.sh --prepare
```

This creates a new `runs/batch_.../` directory with `route_plan.json` and
`preview_G0.tcl`. It **does not draw any wires**. A prepared run can also
be executed later with `--execute --resume <that run directory>`.

## 2. Continue from your *already verified* G0 trial (recommended)

Your working G0 trial was saved here:

```bash
SEED=/home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation/Sklansky4SingleNetRouter/runs/trial_20261202_011840/Sklansky_4bit_Placed_G0_Trial.mag
ls -lh "$SEED"
bash run.sh --execute --seed-g0 "$SEED" --max-nets 3 --max-candidates 16
```

The seed is **not trusted just because it exists**. The program verifies its
22 gate placements are identical to the original, then runs a **fresh**
Magic DRC and extraction. It checks all three G0 terminal connections and
all other signal terminals for accidental shorts. Only then does it keep
G0 and attempt **three additional** internal nets.

If the user trial is no longer available, start from the original placement:

```bash
bash run.sh --execute --max-nets 3 --max-candidates 16
```

This first attempts G0 again, using the exact same baseline painting geometry
as the proven single-net experiment.

## 3. Examine the results / resume

From `Sklansky4IncrementalRouter`:

```bash
RUN=$(find runs -mindepth 1 -maxdepth 1 -type d -name 'batch_*' | sort | tail -n 1)
echo "$RUN"
python3 - "$RUN/progress.json" <<'PY'
import json, sys
p=json.load(open(sys.argv[1]))
print('Status:',p['status'])
print('Verified internal nets:',len(p['accepted']),'/17')
print('Accepted:',', '.join(p['accepted']) or '(none)')
print('Unrouted so far:',', '.join(sorted(p['failed'])) or '(none)')
print('Power routed:',p['power_routed'])
print('Full LVS passed:',p['full_adder_lvs_passed'])
PY
```

Continue the same saved placement with more nets and a larger route search:

```bash
bash run.sh --execute --resume "$RUN" --max-nets 17 --max-candidates 32
```

Every resume **rechecks the saved layout** with Magic DRC and extracted-net
connectivity before touching it. Search candidate positions advance rather
than repeating earlier unsuccessful candidates. `--max-nets` counts net attempts
in that invocation, not the cumulative number.

## 4. Open the latest checkpoint

```bash
cd "$RUN"
magic -rcfile /usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc Sklansky_4bit_Routed
```

Press `v` to fit the layout. Gate instance names are unchanged; inspect them
with `grep '^use ' Sklansky_4bit_Routed.mag` (should count **22**). Previous
accepted snapshots are under `checkpoints/after_XX_NET.mag`, logs under
`attempt_logs/`, and the machine-readable status is `progress.json`.

**An exit status 6 means at least one net was not routed within the attempted
budget**. That is not a successful full route; inspect `progress.json` and
then resume to try additional candidate geometries. A crash or failed Magic
command is not treated as a successful route.

## Verification and limitations

- Every candidate is saved, then reloaded in a *fresh Magic process* for DRC.
  This avoids the misleading immediate-session 62-error report from the
  earlier G0 trial, which rechecked as zero after a fresh load.
- After a clean DRC, `extract all` / `ext2spice lvs` creates a transistor-level
  netlist. We compare **actual extracted top-level A/B/Y nodes**, interpreting
  `.subckt` pin order separately for AND, OR, XOR.
- We ensure all previously accepted signal nets remain connected. We also
  check accidental merges among all 30 distinct logical signals (including
  still-unrouted inputs and output-only signals).
- This only establishes *signal-terminal connectivity*. It does not substitute
  for Netgen whole-adder LVS, and it does not prove correct power/ground or
  parasitics.
- **Do not run the old Magic `route` engine**: your installed SKY130 PDK has
  empty `router` and `mzrouter` sections and the legacy engine crashed (-11).
  This tool uses explicit `paint` geometry and avoids that router entirely.
- Original placed layout and all six master cell layouts are never overwritten.
- There is no need to reinstall or edit the SKY130 PDK.

## Unit tests

```bash
python3 -m unittest discover -s tests -v
```

The supplied code and static tests were checked outside your Docker image.
The actual Magic DRC/extraction checks must run on your machine, and the
package does **not** claim that all 17 nets are already routed.
