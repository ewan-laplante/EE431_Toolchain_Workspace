# Sklansky4: forced-DRC and signal-terminal surround patch

## Status and scope

This is a **code patch**, not an LVS/DRC-certified physical layout. The existing
4-bit layout with 1,253 forced DRC errors is **not** replaced. The archive
contains only the updated routing/verification scripts, a shared geometry
recipe and regression tests. The six SKY130 gate masters, all `.mag` layout
outputs, original Xschem schematics, existing routing logs, and LVS reference
are untouched.

The supplied old layout was observed to return zero from an incomplete DRC
audit, but 1,253 when checked with `drc check` over the whole area. The
individual masters and gates-only 4-bit placement passed DRC. The reported
errors include li.5, licon.8, met1.4, met1.5, via.5a.

Changes:

1. `magic/router/contact_recipe.py`: a common, explicit contact-surround
   layout recipe for poly, local-interconnect, and metal1 signal pins.
   Conservative surrounds target SKY130 poly-contact, LI contact, M1 contact,
   and via1 enclosures. They are **candidates**, not a DRC waiver.
2. `magic/router/internal/route_batch.py` and `magic/router/io/route_io.py`:
   use the recipe at each terminal instead of the original bare contacts.
3. `magic/placer/place_4bit.py`, all three router audit functions, and
   `magic/verification/pipeline.py`: explicitly set the full 4-bit checking
   box, run `drc check`, then `drc catchup` before counting violations.
4. The pipeline copies the shared recipe into its isolated internal, I/O,
   and power stage directories. This is important: it never runs the original
   router scripts in place.
5. `magic/verification/test_forced_drc_patch.py`: unit tests for geometry
   enclosure, isolated imports, DRC commands, and master hashes.

## Install in the **4-bit workspace** (not the 8-bit project)

You should be in the directory containing `magic/`, `sch/`, and `scripts/`, e.g.

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
pwd
# Preserve the original scripts, layouts, logs, and checkpoint history:
cp -a magic "magic_backup_before_forced_drc_$(date +%Y%m%d_%H%M%S)"
# Replace only the scripts shipped in this archive (edit path to download):
unzip -o /path/to/Sklansky4_DRC_Router_Patch.zip
```

**Do not** unzip this into the 8-bit workspace. The 8-bit extension uses the
verified 4-bit layout as its starting point; that seed must be rebuilt first.

## Run static tests

```bash
python3 -m unittest discover -s magic/verification -p 'test*.py' -v
python3 -m unittest discover -s magic/placer/tests -v
python3 magic/verification/pipeline.py --preflight
```

The static checks do **not** establish physical correctness. They confirm
that the master cells remain unchanged and the scripts are loadable.

## Regenerate and check physical 4-bit layout (inside EE431 Docker)

```bash
python3 magic/verification/pipeline.py | tee sklansky4_forced_drc_rebuild.log
```

This starts a **new** timestamped run in `magic/verification/runs/clean_*/`
without changing the original `.mag` files or old reports. The pipeline
stops if any saved candidate has nonzero forced-full DRC or bad extracted
connectivity. It can also stop if the more conservative contact geometry
creates a different spacing rule violation or cannot find a legal candidate.
That is a **safe failure**, not permission to relax DRC or LVS.

The final report must be from the **new** run and contain:

```text
"status": "PASS_DRC_0_LVS_ALIGNED_REFERENCE"
```

The final `final_lvs/magic_final.log` must show:

```text
INDEPENDENT_FINAL_DRC: 0
```

The final `final_lvs/lvs_report.txt` must show:

```text
Final result: Circuits match uniquely.
```

If the run fails, do not use the generated layout as an 8-bit seed. The run
folder has `internal.log`, `io.log`, `power.log` and per-candidate audit logs
with newly forced DRC details. Provide the failed run's report and logs to
adjust the physical recipe or terminal-location strategy if necessary.

## After a passing 4-bit rebuild

Only after the **new** run passes both forced DRC and Netgen LVS should you
copy its `final_lvs/Sklansky_4bit_Power_Routed.mag` and the six source master
layouts to the 8-bit project's `magic/blocks/lower4/` seed directory (with a
backup first). Existing 8-bit placement/routing scripts are not patched by
this archive. Repeat the 8-bit preflight, then a fresh 8-bit run.

## Important limitation

No Magic executable, SKY130A PDK, or Netgen executable is available in the
artifact-building environment; this patch passed Python source and unit
checks but has **not** passed a transistor-level Magic DRC or Netgen LVS run.
Contact expansion is not guaranteed to solve every physical constraint. The
pipeline intentionally refuses success unless the physical toolchain verifies
it. Never treat the previous 4-bit report or the gate-only test as final DRC.
