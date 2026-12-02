# 4-Bit Sklansky Adder — CircuitVerse, Xschem, SKY130 and Magic

**Project guide and verification record**  
**Scope:** 4-bit unsigned adder, transistor-level schematic simulation, automated physical placement/routing, Magic DRC, and Netgen LVS. **The project stops at LVS.**

This README replaces the earlier Xschem-only workspace guide and incorporates the testbench repair notes and completed Magic workflow. Commands are intended to be run **inside the EE431 Docker container** unless otherwise stated.

> **Verification summary:** The schematic-level design previously passed the exhaustive **256 input-combination** ngspice test. The completed 4-bit Magic design separately reached **0 DRC violations**, and Netgen reported **`Final result: Circuits match uniquely.`** against an **interface-aligned** Xschem SPICE reference. Re-run the commands below when changing source files or moving the workspace. These are distinct checks; LVS is not a substitute for functional simulation.

## 1. Design at a glance

| Item | Implementation |
| --- | --- |
| Architecture | 4-bit Sklansky (parallel-prefix) adder |
| Inputs | `A0`–`A3`, `B0`–`B3` (8 signals) |
| Physical outputs | `S0`–`S3`, `Cout` (5 signals) |
| Supplies | `VDD`, `GND`; 1.8 V schematic testbench |
| Custom gate instances | **22:** 11 AND, 4 OR, 7 XOR |
| Custom Magic masters | `AND`, `OR`, `XOR`, `NAND`, `NOR`, `inverter` |
| Internal signal routes | **17/17** |
| Physical I/O signal ports | **13/13** |
| Cell power connections | **44/44** (VDD + GND for each of 22 gates) |
| Physical layout top cell | `Sklansky_4bit_Power_Routed` |
| Schematic top subcircuit | `Sklansky_4bit_custom_SKY130` |
| Physical verification | Magic `drc(full)` = **0**; Netgen LVS **match** with aligned reference |

The schematic additionally exposes an internal group-propagate output `P3_0`, and it calls the carry output `G3_0`. The physical interface intentionally uses `Cout` and does not export `P3_0`. **See [Section 9](#9-what-the-lvs-result-does-and-does-not-prove).**

## 2. Current workspace layout

The structure below reflects the current Ubuntu Files screenshot, rather than the old archived folder tree:

```text
Sklansky_4bit_Adder/
└── workspace/
    ├── circuit_verse/          # CircuitVerse source/design assets
    ├── devices/                # Local Xschem symbols
    ├── docs/                   # Connections and supporting notes
    ├── layout/                 # Older/supporting layout material, if retained
    ├── magic/                  # Active physical-design workspace
    │   ├── cells/              # Six Magic master cells (corrected XOR.mag)
    │   ├── placer/             # 22-gate placement generator + reference data
    │   ├── router/             # Internal, I/O, power routing + XOR audits
    │   └── verification/       # End-to-end DRC/LVS pipeline and run reports
    │       ├── reference/      # Imported, interface-aligned Xschem SPICE
    │       └── runs/           # Generated reproducibility results
    ├── sch/                    # Xschem gate, adder and testbench .sch/.sym
    ├── scripts/                # Xschem/ngspice simulation and checks
    ├── simulation_results/     # Generated SPICE, waveforms and logs
    ├── README.md               # This guide
    ├── README_old.md           # Previous guide, optional historical copy
    ├── REPAIR_NOTES.md         # Previous repair notes, included below
    └── xschemrc                # Project-local Xschem library configuration
```

There are also individual technical READMEs in `magic/placer/`, `magic/router/`, and `magic/verification/`. This top-level README is the **single starting point** for operating the project.

**Workspace root** (run this whenever opening a new terminal):

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
pwd
```

Commands under `scripts/` expect the **workspace root** as the working directory. Run `bash scripts/run_exhaustive.sh`, not `cd scripts && bash run_exhaustive.sh`. The Magic runner can also be invoked from this root using `python3 magic/verification/pipeline.py`.

## 3. Tool setup and project health checks

Check that the EE431 Docker environment exposes the installed tools:

```bash
command -v xschem
command -v ngspice
command -v magic
command -v netgen
python3 --version
```

### Configure Xschem symbols

```bash
python3 scripts/setup_sky130_symbols.py
```

This helper locates the SKY130 transistor symbols and updates the local `xschemrc` while retaining project-specific settings. The local `devices/` folder may contain `ipin.sym`, `opin.sym`, `iopin.sym` and `lab_pin.sym`. The project `sch/` and SKY130 symbol libraries must remain available on Xschem's library path.

If the SKY130 FET symbols cannot be found:

```bash
find /usr /opt /home -type f -path '*/sky130_fd_pr/nfet3_01v8.sym' 2>/dev/null
```

Check the resolved symbol location and rerun `scripts/setup_sky130_symbols.py`.

### Configure ngspice models

```bash
python3 scripts/configure_models.py
```

The expected SKY130 model library is:

```text
/usr/local/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice
```

If discovery fails:

```bash
python3 scripts/configure_models.py /usr/local/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice
```

### Check the schematic/testbench structure

```bash
python3 scripts/verify_testbench_structure.py
```

**Important cleanup caveat:** The earlier `scripts/verify_package.py` was documented as requiring files under `original_uploads/`. Your current screenshot no longer shows that directory. Consequently, **do not assume `python3 scripts/verify_package.py` will pass after deleting `original_uploads/`**. If it fails because the archival originals are missing, that is a dependency of the legacy packaging check—not evidence that the current simulation or Magic layout is wrong. Restore an archived copy if you need that particular check, or revise the script deliberately to validate the active `sch/` tree instead; do not silently bypass other errors.

The automated Magic pipeline has its **own** preflight check and does **not** rely on the legacy `original_uploads/` directory.

## 4. Xschem schematics and the recorded repairs

### Open the adder or testbench

Run from `workspace/`:

```bash
xschem sch/Sklansky_4bit_custom_SKY130.sch
xschem sch/Sklansky_4bit_tb.sch
```

Open a particular gate:

```bash
xschem sch/AND.sch
xschem sch/OR.sch
xschem sch/XOR.sch
xschem sch/NAND.sch
xschem sch/NOR.sch
xschem sch/Inverter.sch
```

Press `f` inside Xschem to fit the drawing. The adder uses custom transistor-level gates; the testbench supplies eight independent pulse inputs and 1.8 V power.

### Repairs made after the first ngspice logs

These changes were made to address the earlier testbench/symbol issues:

| File | Recorded change | Why it matters |
| --- | --- | --- |
| `sch/Sklansky_4bit_tb.sch` | Removed erroneous vertical connections between a pulse-source ground and the next input's positive node (`A1`, `A2`, `A3`, `B1`, `B2`, `B3`). | Avoids `Net shorted: 0 - A1` and a shorted voltage source such as `vb3`. |
| `sch/XOR.sch` | Removed transistor **M6**, which coincided exactly with **M1**. | Corrects the duplicate schematic device. **This changed the schematic implementation**, so stale simulations must not be reused. |
| `scripts/setup_sky130_symbols.py` | Checks for the SKY130 FET symbols and safely updates the local Xschem library search path. | Prevents missing-symbol failures and preserves local settings. |
| `scripts/run_exhaustive.sh` | Sets up symbols before netlisting and stops on errors. | Prevents stale waveforms from being interpreted as a new pass. |
| `scripts/verify_testbench_structure.py` | Adds checks for input-source separation and the XOR overlap. | Catches these specific schematic regressions early. |

The old repair notes said the untouched schematic including M6 was saved as `original_uploads/XOR.sch`. **Because `original_uploads/` is no longer present in the current screenshot, that specific backup may have been removed.** Restore from an independent archive if you need the pre-repair schematic.

> **Two distinct XOR fixes:** The removal of overlapping **M6 in `sch/XOR.sch`** was a *schematic* repair. The later `magic/cells/XOR.mag` repair added a *physical contact and interconnect* and fixed power-pin labeling. One repair does not replace the other.

## 5. Run the 256-vector transistor-level simulation

From `workspace/`:

```bash
bash scripts/run_exhaustive.sh
```

The runner checks the testbench, sets up symbols/models, generates SPICE with headless Xschem, simulates with ngspice, and verifies the results across all **256** combinations of the eight input bits.

**Expected functional-pass message** (the message must come from the current run, not an old log):

```text
PASS: all 256 A/B input combinations; all four sums, carry-out G3_0, and P3_0
```

It checks `S0`–`S3`, `G3_0` (carry-out), and `P3_0` (group propagate) against the applied A/B inputs. Generating transient rows alone is **not** a functional pass; rely on the final Python verifier result.

Specify the PDK model library explicitly if needed:

```bash
bash scripts/run_exhaustive.sh /usr/local/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice
```

### Logs and saved-waveform recheck

```bash
ls -lh simulation_results/
tail -n 80 simulation_results/xschem_netlist.log
tail -n 80 simulation_results/ngspice.log
python3 scripts/verify_waveforms.py simulation_results/sklansky4_transient.dat
```

The last command tests an **existing** waveform only. If any schematic or stimulus changed, run `bash scripts/run_exhaustive.sh` to generate fresh data.

For diagnostic searches:

```bash
grep -inE 'error|fatal|symbol not found|overlapped|shorted|undriven' \
    simulation_results/xschem_netlist.log simulation_results/ngspice.log
```

A `grep` with zero matches may exit with status 1; that alone is not a test failure.

## 6. Magic physical-design organization and completed work

The active physical workflow lives **only** under `magic/`:

| Folder | Role |
| --- | --- |
| `magic/cells/` | Source Magic master layouts for AND, OR, XOR, NAND, NOR and inverter. Includes the **corrected** XOR. |
| `magic/placer/` | Reads bundled CircuitVerse and connection information, places all 22 gate instances, and writes placement artifacts. |
| `magic/router/internal/` | Connects 17 internally driven signal nets using adaptive incremental routing. |
| `magic/router/io/` | Connects eight input and five output signals to top-level pins. |
| `magic/router/power/` | Connects 22 VDD and 22 GND terminals to global supplies. |
| `magic/router/xor_checks/` | Independently checks the repaired XOR's four-NAND circuit and supplies after extraction. |
| `magic/verification/` | Fresh end-to-end runner, LVS reference import, final DRC/LVS, and generated reports. |

**What was physically changed in `magic/cells/XOR.mag`:**

1. Added a polysilicon contact to the previously disconnected `NAND_0/A` input.
2. Added a local-interconnect bridge to the actual XOR `A` connection.
3. Relocated the `VDD` and `GND` labels from nonconductive space onto the existing Metal1 supply rails.
4. Re-extracted and checked the four-NAND XOR network, supplies, and full-adder connectivity.

The accepted corrected XOR hash is:

```text
87f14387af3b87c3f6e626f86af68193c0177132e0034442c7f97cb9df30b152
```

The known old physical master hash was:

```text
75544881d768b4fae2e475b54ccb71e0c3157e54fdfb98a7231ddf68f10fba1d
```

Previously confirmed **active** layouts in the standalone XOR workspace and the 4-, 8- and 16-bit adder cell folders all matched the **corrected** hash. Historical copies under `.magic_legacy_backup_*` and `magic/verification/xor_backups/` may intentionally retain the older file. Do not overwrite the corrected active files with those backup copies. Matching XOR hashes do **not** independently prove that the 8-/16-bit complete adders pass DRC or LVS.

The new Magic pipeline starts from the six source `.mag` cells, its bundled CircuitVerse/connection data, and an imported LVS reference. **It does not read the old `magic/automation/` scripts or their successful saved checkpoints.**

## 7. Regenerate placement, routing, DRC, and LVS from scratch

Run these commands from **`workspace/`**.

### 7.1 Import the current Xschem reference

If `magic/verification/reference/Sklansky4_reference_aligned.spice` already exists and the schematic has **not** changed, you may skip this step. Otherwise, first regenerate the schematic netlist with the simulation flow (Section 5), then import it:

```bash
python3 magic/verification/prepare_reference.py simulation_results/Sklansky_4bit_tb.spice
```

This creates:

```text
magic/verification/reference/Sklansky4_reference_aligned.spice
magic/verification/reference/SOURCE.txt
```

The copy contains the schematic subcircuits but aligns the **top-level interface**: it consistently renames `G3_0` to `Cout` in the top-level circuit and removes only the external `P3_0` pin, retaining the `P3_0` internal node. Transistor instances and connectivity are preserved; the source `.sch` and `.spice` files are not modified.

### 7.2 Check the source masters and reference

```bash
python3 magic/verification/pipeline.py --preflight
```

Expected indication:

```text
STATIC PREFLIGHT PASS: all 6 exact verified gate cells, bundled placer data, reference SPICE
```

This checks the input hashes and files; **it does not run Magic or LVS**.

### 7.3 Reproduce the full layout and final verification

```bash
python3 magic/verification/pipeline.py
```

The runner starts with a new placement and performs:

1. Place **22** named gates from the supplied masters.
2. Route and check **17** internal nets.
3. Route and check **13** signal I/O ports.
4. Independently DRC-check and extract the corrected XOR.
5. Route and check **44** individual VDD/GND connections.
6. Load the completed layout in Magic, run **`drc(full)`**, and extract SPICE.
7. Run **Netgen LVS** against the interface-aligned Xschem reference.

The final status required for a passing **fresh reproduction** is:

```text
REPRODUCTION VERIFIED: PASS_DRC_0_LVS_ALIGNED_REFERENCE
```

Check the actual report; do not infer success merely because the pipeline created files:

```bash
RUN=$(find magic/verification/runs -maxdepth 1 -type d -name 'clean_*' | sort | tail -n 1)
python3 -m json.tool "$RUN/reproduction_report.json" | head -n 90
```

The report must contain:

```json
"status": "PASS_DRC_0_LVS_ALIGNED_REFERENCE"
```

The output for each fresh run is retained under `magic/verification/runs/clean_<timestamp>/`. Notable files are:

```text
reproduction_report.json
placer.log
internal.log
io.log
power.log
placement/Sklansky_4bit_Placed.mag
final_lvs/Sklansky_4bit_Power_Routed.mag
final_lvs/Sklansky4_layout_lvs.spice
final_lvs/Sklansky4_reference_aligned.spice
final_lvs/magic_final.log
final_lvs/netgen.log
final_lvs/lvs_report.txt
```

To inspect the latest verification verdict:

```bash
grep 'INDEPENDENT_FINAL_DRC:' "$RUN/final_lvs/magic_final.log"
grep -i 'Final result:' "$RUN/final_lvs/lvs_report.txt"
```

Expected pass lines:

```text
INDEPENDENT_FINAL_DRC: 0
Final result: Circuits match uniquely.
```

The previous manually routed/extracted design already reported DRC **0** and the aligned-reference Netgen match. A new pipeline run provides **independent reproducibility evidence** only when its own report reaches the PASS status above.

## 8. What to do after changing a design file

### If an Xschem schematic, testbench, or gate changes

1. Save the updated schematic in `sch/`.
2. Run the structural test: `python3 scripts/verify_testbench_structure.py`.
3. Run `bash scripts/run_exhaustive.sh` and require a **fresh** 256-case functional PASS.
4. Re-import the new `simulation_results/Sklansky_4bit_tb.spice` using `magic/verification/prepare_reference.py`.
5. Re-run the complete `magic/verification/pipeline.py` and require DRC 0 / LVS match.

If you change the schematic topology, the physical layout may also need modifying. **The Magic placer uses its own bundled `magic/placer/reference/Sklansky_4bit_custom_SKY130.sch`, `gate_connections.csv`, and CircuitVerse source; it does not automatically ingest edits to the live `sch/` folder.** For real connectivity changes, reconcile those placement references and routing inputs deliberately before rerunning. LVS comparing an unchanged layout against a changed schematic is expected to fail until they are reconciled.

### If a Magic cell master changes

The clean pipeline deliberately validates the six **exact verified cell hashes**. Editing a master is not a routine supported change: it will fail preflight until the new geometry is separately checked and the verification baseline is intentionally revised. Do **not** simply edit the expected hash to suppress a discrepancy. Recheck the changed master with DRC/extraction, rerun the full adder DRC/LVS, and record the new verified baseline.

### If you need to check other XOR libraries

From the workspace root:

```bash
python3 magic/verification/sync_xor.py /home/ee431/workspace/EE431_Toolchain_Workspace
```

This is a **read-only preview**. The previously inspected active XOR files all already matched the repaired hash; there is no need to apply it again. The optional `--apply` operation is for **exact old-hash copies only**, and it creates backups. Recheck the full designs if any cell library changes.

## 9. What the LVS result does and does not prove

The original Xschem SPICE defines this interface:

```spice
.subckt Sklansky_4bit_custom_SKY130 A0 B0 A1 B1 A2 B2 A3 B3 S0 S1 S2 S3 G3_0 P3_0 VDD GND
```

The extracted Magic layout defines:

```spice
.subckt Sklansky_4bit_Power_Routed A0 B0 A1 B1 A2 B2 A3 B3 S0 S1 S2 S3 Cout VDD GND
```

The first Netgen comparison against the **unaltered schematic** found a uniquely matching **internal circuit** but failed **top-level pin matching**: `Cout` versus `G3_0`, plus the schematic-only external `P3_0` pin.

The reference import script deliberately creates an **LVS-only** comparison copy by renaming the exposed carry pin `G3_0` to `Cout` and removing `P3_0` from the external pin list **while retaining it as an internal net**. With that aligned interface, Netgen reported:

```text
Final result: Circuits match uniquely.
```

This is a valid **interface-aligned hierarchical LVS pass** and verifies that the extracted topology matches the chosen reference. It is **not** a claim that the original schematic's 16-pin external interface is identical to the physical layout's 15-pin interface. For an exact unmodified-reference pin match, the physical top would need to expose `P3_0` and use the schematic's `G3_0` carry pin name.

Also, DRC and LVS do **not** establish post-layout propagation delay, parasitic-aware power, reliability, or fabrication signoff. Those tasks are deliberately **out of scope** for this project.

## 10. Backups, historical files, and safe cleanup

Before substantial edits, back up the entire workspace from its **parent** folder:

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder
tar -czf "workspace_backup_$(date +%Y%m%d_%H%M%S).tar.gz" workspace
ls -lh workspace_backup_*.tar.gz
cd workspace
```

Avoid deleting these active paths:

- `sch/`, `scripts/`, `devices/`, `xschemrc` — schematic simulation inputs.
- `magic/cells/`, `magic/placer/`, `magic/router/`, `magic/verification/` — reproducible physical flow.
- `simulation_results/Sklansky_4bit_tb.spice` until it has been imported into `magic/verification/reference/` (it can otherwise be regenerated through the simulator flow).

`README_old.md` and `REPAIR_NOTES.md` are now represented in this consolidated guide; retain them as history or archive them after reviewing this file. The hidden `.magic_legacy_backup_*` and `magic/verification/xor_backups/` folders contain useful rollback copies—avoid deleting them until you have a complete workspace backup and have verified the current flow.

If `original_uploads/` was removed, **do not delete or overwrite other copies expecting this guide to restore it**. The active simulation uses `sch/`, but the legacy `verify_package.py` may still refer to the archival folder (Section 3).

`layout/` is not the active automated Magic routing tree in the current organization. Do not delete it solely because the live flow is under `magic/`; first inspect its contents for independent layouts or reports.

## 11. Troubleshooting

| Symptom | Check |
| --- | --- |
| Xschem cannot locate a transistor symbol | Run `python3 scripts/setup_sky130_symbols.py`; verify the SKY130 library and `xschemrc`. |
| ngspice reports input short/shorted VSRC | Inspect `sch/Sklansky_4bit_tb.sch` and run `scripts/verify_testbench_structure.py`. |
| Simulation prints rows but no final 256-case PASS | Inspect `simulation_results/ngspice.log` and `scripts/verify_waveforms.py`; do not reuse old output. |
| `verify_package.py` fails because `original_uploads` is absent | Restore an archival original or update that legacy packaging check intentionally; keep using the independent Magic checks. |
| Magic `--preflight` reports wrong XOR hash | Compare `sha256sum magic/cells/XOR.mag` to Section 6; do not replace a verified master with an old snapshot. |
| Full Magic reproduction fails | Inspect the latest `magic/verification/runs/clean_*/reproduction_report.json` and its corresponding stage log. |
| DRC is nonzero | Inspect `final_lvs/magic_final.log` or the failing candidate's DRC log. |
| LVS reports a port mismatch | Check reference import and distinguish `G3_0`/`Cout` and the extra original `P3_0` port. |
| LVS reports device or connectivity differences | Inspect `final_lvs/lvs_report.txt`, not just the number of gates. |

## 12. Quick command reference

**All commands below start from the workspace root:**

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
```

| Task | Command |
| --- | --- |
| Open top schematic | `xschem sch/Sklansky_4bit_custom_SKY130.sch` |
| Open testbench | `xschem sch/Sklansky_4bit_tb.sch` |
| Open XOR schematic | `xschem sch/XOR.sch` |
| Configure Xschem symbols | `python3 scripts/setup_sky130_symbols.py` |
| Configure SKY130 models | `python3 scripts/configure_models.py` |
| Check testbench repair | `python3 scripts/verify_testbench_structure.py` |
| Simulate all 256 inputs | `bash scripts/run_exhaustive.sh` |
| Check saved waveform only | `python3 scripts/verify_waveforms.py simulation_results/sklansky4_transient.dat` |
| Import SPICE LVS reference | `python3 magic/verification/prepare_reference.py simulation_results/Sklansky_4bit_tb.spice` |
| Preflight Magic inputs (no Magic executed) | `python3 magic/verification/pipeline.py --preflight` |
| **Rebuild and verify layout through LVS** | **`python3 magic/verification/pipeline.py`** |
| Inspect corrected XOR hash | `sha256sum magic/cells/XOR.mag` |
| Scan other XOR masters (no modifications) | `python3 magic/verification/sync_xor.py /home/ee431/workspace/EE431_Toolchain_Workspace` |

**Completion criteria:** Fresh schematic functional verification (when applicable), six corrected Magic masters, all 22 gate instances placed, 17 internal nets/13 signal ports/44 supply taps verified, **0 full-layout DRC errors**, and **Netgen `Circuits match uniquely` against the documented interface-aligned Xschem reference**. No additional physical-design stages are required for the chosen LVS stopping point.
