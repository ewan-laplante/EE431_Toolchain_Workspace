# 4-Bit Sklansky Adder — Xschem / SKY130 Workspace

A command-by-command guide for the **reorganized** 4-bit Sklansky adder project. It explains **where** to run each command, **which commands to run in order**, and **what a successful result looks like**.

> **Status:** The custom SKY130 transistor-level 4-bit adder previously passed all **256** input combinations in ngspice before the workspace reorganization. After moving files, rerun the full test to confirm the new paths work. Functional verification does **not** replace layout DRC, LVS, or post-layout timing verification.

## 0. Important paths and rules

**Environment:** Run the terminal commands **inside the EE431 Docker container** unless otherwise noted. The paths below match the workspace location shown in your terminal output.

**Workspace root (`workspace/`):**

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
pwd
```

If your project was moved, adjust that `cd` path. In the remainder of this README, **"run from workspace root" means run the `cd` command above first**. Open a new terminal? Run it again.

**Parent folder (for backups):**

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder
```

**Don't run commands from `sch/` or `scripts/` unless a task explicitly tells you to.** The updated scripts expect the **workspace root** as their working directory. In particular, use `bash scripts/run_exhaustive.sh`, not `cd scripts && bash run_exhaustive.sh`.

## 1. Expected folder structure

```text
Sklansky_4bit_Adder/
├── workspace/
│   ├── sch/
│   │   ├── Sklansky_4bit_custom_SKY130.sch
│   │   ├── Sklansky_4bit_custom_SKY130.sym
│   │   ├── Sklansky_4bit_tb.sch
│   │   ├── TB_VSOURCE.sym
│   │   ├── TB_SPICE_COMMANDS.sym
│   │   ├── AND.sch / AND.sym
│   │   ├── OR.sch / OR.sym
│   │   ├── XOR.sch / XOR.sym
│   │   ├── NAND.sch / NAND.sym
│   │   ├── NOR.sch / NOR.sym
│   │   └── Inverter.sch / Inverter.sym
│   ├── scripts/
│   │   ├── run_exhaustive.sh
│   │   ├── configure_models.py
│   │   ├── setup_sky130_symbols.py
│   │   ├── verify_package.py
│   │   ├── verify_testbench_structure.py
│   │   └── verify_waveforms.py
│   ├── simulation_results/      # generated SPICE netlists, logs, waveform data
│   ├── layout/                  # future Magic layout files
│   ├── docs/                    # gate_connections.csv, notes
│   ├── devices/                 # locally copied built-in Xschem symbols
│   ├── original_uploads/        # original unmodified source files
│   ├── xschemrc                 # local Xschem library configuration
│   └── README.md                # this guide
└── workspace_backup_*.tar.gz   # backups created from parent folder
```

Check what is actually present **from workspace root**:

```bash
pwd
find . -maxdepth 2 -type f | sort
```

If you still have `.sch`, `.sym`, `.py`, and `.sh` files mixed together in the root, the one-time reorganization has **not** been completed. Do **not** run the reorganized commands until the files and script paths are updated.

---

## 2. First-time setup after reorganizing (once)

**Where:** workspace root. **Order:** commands 1–4.

**1 — Enter workspace and check tools.**

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
command -v xschem
command -v ngspice
python3 --version
```

Each command should return a path or Python version. If a tool isn't installed/on `PATH`, fix the EE431 environment before proceeding.

**2 — Configure SKY130 transistor symbols and local schematic paths.**

```bash
python3 scripts/setup_sky130_symbols.py
```

This finds `sky130_fd_pr` symbols, updates the local `xschemrc`, and should include the `sch/` and `devices/` directories in the Xschem library search path. Keep the local `devices/` copies of `ipin.sym`, `opin.sym`, `iopin.sym`, and `lab_pin.sym` if your installation needs them.

**3 — Configure the ngspice SKY130 TT model library.**

```bash
python3 scripts/configure_models.py
```

Expected library path in your EE431 environment:

```text
/usr/local/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice
```

If automatic model discovery fails, use the explicit model path:

```bash
python3 scripts/configure_models.py /usr/local/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice
```

**4 — Check the project files and testbench structure.**

```bash
python3 scripts/verify_package.py
python3 scripts/verify_testbench_structure.py
```

Expected: both checks report **PASS**. `verify_package.py` also requires your archived original files under `original_uploads/`. A structural PASS means references and pin definitions look consistent; it does **not** prove electrical function.

**Setup note:** `bash scripts/run_exhaustive.sh` also calls the symbol-setup and model-configuration helpers automatically. You usually do not need to rerun Steps 2–3 manually after a successful first setup.

---

## 3. Open and inspect the 4-bit adder schematic

**Where:** workspace root. **Order:** enter directory, launch Xschem.

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
xschem sch/Sklansky_4bit_custom_SKY130.sch
```

Inside Xschem, press **`f`** to fit the design to the window. You should see the custom AND / OR / XOR gates and signal labels.

**To open a particular custom gate**, run one of these commands **from workspace root**:

```bash
xschem sch/AND.sch
xschem sch/OR.sch
xschem sch/XOR.sch
xschem sch/NAND.sch
xschem sch/NOR.sch
xschem sch/Inverter.sch
```

You can also navigate into a gate hierarchy from within the Xschem editor.

---

## 4. Open the exhaustive testbench schematic

**Where:** workspace root.

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
xschem sch/Sklansky_4bit_tb.sch
```

The testbench contains the 4-bit adder symbol, eight independent PULSE input sources, a **1.8 V** supply, and an ngspice transient-analysis setup. This is a **4-bit unsigned adder with no external carry-in**.

---

## 5. Run the complete 256-case transistor-level simulation

**Where:** workspace root. **Order:** enter directory, run script, read PASS/FAIL.

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
bash scripts/run_exhaustive.sh
```

The script should perform these operations, in order:

1. Check testbench and hierarchical pin structure.
2. Configure SKY130 symbol-library paths in `xschemrc`.
3. Configure the SKY130 TT transistor model in the testbench.
4. Generate the hierarchical SPICE netlist using headless Xschem.
5. Simulate the netlist with ngspice.
6. Read the generated waveform table and verify **every one of the 256** A/B input combinations.

**Success message:**

```text
PASS: all 256 A/B input combinations; all four sums, carry-out G3_0, and P3_0
```

**Important:** A message such as `No. of Data Rows : 30457` only shows that ngspice produced transient data. You need the **final Python PASS** to conclude that all outputs matched. The ngspice message `No ".plot", ".print", or ".fourier" lines; no simulations run` can appear when analysis is performed inside a `.control` block; judge success by the generated data and the waveform verifier.

If you need to specify the model library explicitly, run **from workspace root**:

```bash
bash scripts/run_exhaustive.sh /usr/local/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice
```

---

## 6. Verify an EXISTING waveform without rerunning ngspice

**Where:** workspace root. **Order:** make sure waveform exists, run checker.

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
ls -lh simulation_results/sklansky4_transient.dat
python3 scripts/verify_waveforms.py simulation_results/sklansky4_transient.dat
```

This is fast, but it only checks the **existing saved waveform**. If you edited the circuit or testbench, use the full simulation command in **Section 5** to generate fresh results.

The checker verifies:

- `S0`–`S3`: the 4-bit sum (modulo 16)
- `G3_0`: carry-out (`1` when A + B >= 16)
- `P3_0`: group propagate (`1` when each bit position propagates)
- The applied A and B values for all 256 vectors

---

## 7. View simulation results and diagnose failures

**Where:** workspace root.

**Show the generated files:**

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
ls -lh simulation_results/
```

**Read the final ngspice messages:**

```bash
tail -n 80 simulation_results/ngspice.log
```

**Read Xschem netlisting messages:**

```bash
tail -n 80 simulation_results/xschem_netlist.log
```

**Search both logs for common failure messages:**

```bash
grep -inE 'error|fatal|symbol not found|overlapped|shorted|undriven' simulation_results/xschem_netlist.log simulation_results/ngspice.log
```

The `grep` command can produce no matches (exit status 1) when there are no matching messages; that's normal. Treat the test script's exit status and the final waveform PASS/FAIL as the primary result.

**View the generated SPICE netlist header:**

```bash
head -n 80 simulation_results/Sklansky_4bit_tb.spice
```

### Missing symbol troubleshooting

If `devices/ipin.sym`, `devices/opin.sym`, `devices/iopin.sym`, or `devices/lab_pin.sym` is missing, check the local folder and reconfigure library paths **from workspace root**:

```bash
ls devices/*.sym
python3 scripts/setup_sky130_symbols.py
```

If SKY130 FET symbols are missing, locate the library on your system:

```bash
find /usr /opt /home -type f -path '*/sky130_fd_pr/nfet3_01v8.sym' 2>/dev/null
```

Then rerun `python3 scripts/setup_sky130_symbols.py` and restart Xschem. If the scripts or symbols still fail after reorganization, verify that `xschemrc` includes **both** your workspace `sch/` folder and the SKY130 PDK's Xschem library; moving `.sym` files without updating the search path will break references.

---

## 8. Standard workflow after making a schematic change

**Where:** workspace root. **Order matters.**

**1 — Open the schematic:**

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
xschem sch/Sklansky_4bit_custom_SKY130.sch
```

**2 — Edit and save your schematic in Xschem.** Close the editor before running headless netlisting if you want to avoid editing the file at the same time.

**3 — Run structural checks:**

```bash
python3 scripts/verify_package.py
python3 scripts/verify_testbench_structure.py
```

**4 — Rerun the full electrical simulation and verification:**

```bash
bash scripts/run_exhaustive.sh
```

**5 — Confirm the final `PASS: all 256 ...` line.** If you intentionally add or change gate instances, `verify_package.py` may need its expected gate-count check updated before it can pass; do not disable verification just to hide a genuine error.

---

## 9. Make a backup BEFORE major changes

**Where:** **parent `Sklansky_4bit_Adder/`**, not `workspace/`.

**Order:** enter parent, create archive, check archive exists, return to workspace.

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder
tar -czf "workspace_backup_$(date +%Y%m%d_%H%M%S).tar.gz" workspace
ls -lh workspace_backup_*.tar.gz
cd workspace
```

This backs up all schematics, symbols, scripts, configuration, and simulation results. **Do not** run `rm -rf workspace` without first checking the backup and ensuring you really intend to erase local edits.

**Inspect backup contents without restoring anything** (from the parent folder):

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder
tar -tzf workspace_backup_YYYYMMDD_HHMMSS.tar.gz | head -n 30
```

Replace `YYYYMMDD_HHMMSS` with the timestamp from your real archive. Restoring can overwrite newer files, so make a new backup before any restore operation.

---

## 10. Optional: clean generated simulation output

**Where:** workspace root. Only do this if you want to regenerate results from scratch. This does **not** delete schematics or scripts.

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
rm -f simulation_results/Sklansky_4bit_tb.spice \
      simulation_results/xschem_netlist.log \
      simulation_results/ngspice.log \
      simulation_results/sklansky4_transient.dat
bash scripts/run_exhaustive.sh
```

The full runner already removes the old transient waveform before starting, to avoid checking stale data after a failed run. Manual cleanup is usually unnecessary.

---

## 11. Quick command reference

**All of the following commands run from workspace root** (first run `cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace`):

| Task | Command |
| --- | --- |
| Open adder schematic | `xschem sch/Sklansky_4bit_custom_SKY130.sch` |
| Open adder testbench | `xschem sch/Sklansky_4bit_tb.sch` |
| Open an AND gate | `xschem sch/AND.sch` |
| Check installed Xschem | `command -v xschem` |
| Check installed ngspice | `command -v ngspice` |
| Configure SKY130 symbols | `python3 scripts/setup_sky130_symbols.py` |
| Configure SKY130 models | `python3 scripts/configure_models.py` |
| Verify project structure | `python3 scripts/verify_package.py` |
| Verify testbench structure | `python3 scripts/verify_testbench_structure.py` |
| Run full 256-case simulation | `bash scripts/run_exhaustive.sh` |
| Re-check saved waveform | `python3 scripts/verify_waveforms.py simulation_results/sklansky4_transient.dat` |
| View simulator log | `tail -n 80 simulation_results/ngspice.log` |
| View Xschem netlisting log | `tail -n 80 simulation_results/xschem_netlist.log` |

---

## 12. Future layout work (not automated by these scripts)

The `layout/` folder is reserved for **Magic** custom-cell placement, routing, DRC, extraction, and LVS. The available `run_exhaustive.sh` is a **schematic-level transistor simulation and functional test**, not a physical-layout generator. No Magic layout, DRC, LVS, or post-layout run command has been established for this reorganized project yet; add those commands here only after that workflow is configured and tested.

**Recommended development loop:** edit the Xschem schematic -> rerun structural checks -> rerun ngspice exhaustive verification -> implement or update Magic layout -> run DRC/LVS -> perform post-layout simulation and timing/power analysis.
