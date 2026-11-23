# 16-bit Sklansky Adder — Xschem / SKY130 Workspace

This is a **separate workspace** using your corrected CircuitVerse 16-bit extension and the verified 8-bit lower module. It includes your custom transistor-level AND/OR/XOR/NAND/NOR/inverter symbols and schematics, a reusable extension symbol, a complete 16-bit adder symbol, independent testbenches, and verification scripts.

**All commands below are run from** `EE431_Toolchain_Workspace/Sklansky_16bit_Adder/workspace/` **inside your EE431 Docker container** unless otherwise noted. You can change directory from the parent repository with:

```bash
cd Sklansky_16bit_Adder/workspace
```

## 1. Extract the ZIP (one-time, from the repository root)

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace
unzip Sklansky_16bit_Adder_Workspace.zip
cd Sklansky_16bit_Adder/workspace
```

If your ZIP is elsewhere, replace the filename with its absolute path. **Do not extract into the existing 8-bit workspace.**

## 2. Configure libraries and models (first run, inside 16-bit workspace)

```bash
python3 scripts/setup_sky130_symbols.py
python3 scripts/configure_models.py
```

The setup searches the SKY130 PDK installed in your Docker environment. The model command edits the generated testbenches to use the installed `sky130.lib.spice` model. These commands are also called automatically by `run_simulation.sh`.

## 3. Verify the CircuitVerse logic and workspace (inside 16-bit workspace)

```bash
python3 scripts/verify_cv_logic.py
python3 scripts/verify_workspace.py
```

`verify_cv_logic.py` checks all **131,072** independent input combinations of upper bytes A8–A15, B8–B15 and incoming G7_0. `verify_workspace.py` checks Xschem symbol references, gate counts, pin lists and separate voltage sources. These do **not** simulate transistor electrical behavior.

## 4. Open the schematics (inside 16-bit workspace)

```bash
xschem sch/Sklansky_16bit_extension_custom_SKY130.sch
xschem sch/Sklansky_16bit_custom_SKY130.sch
xschem sch/Sklansky_16bit_extension_tb.sch
xschem sch/Sklansky_16bit_tb_quick.sch
```

Use Xschem's hierarchy descent to inspect your custom SKY130 gates.

## 5. Run simulations in order (inside 16-bit workspace)

**First, quick complete 16-bit adder verification (160 directed vectors):**

```bash
bash scripts/run_simulation.sh quick
```

**Second, independent 8–15 extension verification (256 directed vectors):**

```bash
bash scripts/run_simulation.sh extension
```

**Third, more extensive complete-adder verification (1,024 directed and deterministic random vectors):**

```bash
bash scripts/run_simulation.sh stress
```

**Optional — transistor-level exhaustive test of extension only (131,072 vectors, potentially very expensive):**

```bash
bash scripts/run_simulation.sh extension-full
```

An exhaustive transistor-level test of the complete 16-bit adder would require **4,294,967,296 combinations**, so it is intentionally not provided. The corrected CircuitVerse extension has already passed exhaustive **Boolean** testing.

## 6. Recheck saved waveform data without rerunning ngspice

```bash
python3 scripts/verify_waveforms.py simulation_results/sklansky16_quick_transient.dat --mode quick
python3 scripts/verify_waveforms.py simulation_results/sklansky16_extension_transient.dat --mode extension
python3 scripts/verify_waveforms.py simulation_results/sklansky16_stress_transient.dat --mode stress
python3 scripts/verify_waveforms.py simulation_results/sklansky16_extension_full_transient.dat --mode extension-full
```

Only run a checker for a mode after that mode's simulation has generated its waveform file. Each test checks **stimulus inputs and output sums/carry**; it checks analog values against a mid-supply threshold and flags ambiguous output voltages.

## 7. For Magic layout and LVS

1. Create your custom-cell layout and composite Bits 8–15 extension layout in `layout/` (work manually or using a separate place-and-route workflow).
2. Run DRC in Magic for the extension.
3. Extract its SPICE and compare extracted circuit against `sch/Sklansky_16bit_extension_custom_SKY130.sch` with a matching LVS workflow. The extension SPICE interface is `A8 B8 ... A15 B15 G7_0 S8 ... S15 Cout VDD GND` (verify the exact ordered `spice_pin` values in the symbol).
4. Simulate the layout-extracted circuit with the same 256 vectors used by `Sklansky_16bit_extension_tb.sch`, adapting the DUT source to the extracted subcircuit and matching pin order.
5. Compare functional results and delay. **Schematic simulation is not LVS**; successful waveforms cannot prove layout equivalence.

## 8. Directory layout

```text
workspace/
  sch/                  # complete 16-bit/standalone extension .sch and .sym, custom SKY130 cells, testbenches
  scripts/              # library setup, CV audit, static checks, ngspice runner, waveform checks
  docs/                 # corrected-CV audit, gate connection report, directed test vectors
  devices/              # standard local Xschem ipin/opin/lab_pin/iopin symbols
  simulation_results/   # generated SPICE netlists and waveforms, gitignored
  layout/               # future Magic layouts
  original_uploads/     # original source CVs + reference custom cells
  xschemrc              # written by setup script on first use
  README.md
```

## 9. Troubleshooting

**Missing symbols**: run `python3 scripts/setup_sky130_symbols.py` then restart Xschem. Note that transistor symbols also require the SKY130 PDK installed.

**SPICE model not found**: pass the model library explicitly: `bash scripts/run_simulation.sh quick /path/to/sky130.lib.spice`.

**Netlist errors**: inspect `simulation_results/xschem_netlist.log` and confirm hierarchy pins and custom cells.

**Simulation failure or convergence**: inspect `simulation_results/ngspice.log`. A Boolean PASS does not guarantee transistor-level correctness.

**Git permissions**: avoid committing as root inside Docker. Use your Ubuntu host user for git commits/pushes. If `.git/objects` was changed by Docker root, fix ownership from your host only after checking the repository.

## Verification status

- Corrected CV Boolean verification: **PASS** (131,072 upper-byte + incoming-carry combinations).
- Generated workspace structural checks: **PASS** in the packaging environment.
- Xschem GUI, SKY130 ngspice, Magic DRC/LVS: **not executed by the packager**; run these in your Docker environment.
