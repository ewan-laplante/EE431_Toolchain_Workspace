# 8-bit Sklansky Adder — EE431 Xschem / SKY130 Workspace

This is a **separate** project built from your uploaded **8-bit upper-half CircuitVerse extension** plus the previously tested 4-bit Sklansky block. It uses your corrected custom SKY130 AND, OR, XOR, NAND, NOR, and inverter schematics and symbols.

> **CircuitVerse audit:** The uploaded extension is logically correct for all 1,024 combinations of its ten inputs; the full 8-bit composition is correct for all 65,536 logical A/B combinations. Two gate chains (`G5_0` and `G6_0`) are unnecessarily long. The Xschem conversion intentionally preserves the original topology. See [docs/CV_AUDIT.md](docs/CV_AUDIT.md).
>
> **Transistor-level status:** The earlier 4-bit block passed all 256 cases in your Docker container. This NEW 8-bit package has passed static verification and Python Boolean checks only. You still need to run Xschem/ngspice in your container to confirm electrical behavior.

## Directory layout

```text
Sklansky_8bit_Adder/
└── workspace/                         # Run commands from here
    ├── sch/                           # Editable Xschem .sch and .sym files
    │   ├── Sklansky_8bit_extension_custom_SKY130.sch / .sym
    │   ├── Sklansky_8bit_custom_SKY130.sch / .sym
    │   ├── Sklansky_8bit_extension_tb.sch
    │   ├── Sklansky_8bit_tb_quick.sch
    │   ├── Sklansky_8bit_tb_full.sch
    │   ├── Sklansky_4bit_custom_SKY130.sch / .sym
    │   ├── AND, OR, XOR, NAND, NOR, Inverter (.sch and .sym)
    │   ├── TB_VSOURCE.sym, TB_SPICE_COMMANDS.sym
    ├── scripts/                       # Runners and structural/Boolean/waveform checkers
    ├── devices/                       # Portable minimal standard ipin/opin/iopin/lab_pin symbols
    ├── docs/                          # CV audit, netlist connections and quick test patterns
    ├── original_uploads/              # Original CV + verified custom cell copy
    ├── simulation_results/            # Generated .spice, logs and raw output (not committed)
    ├── layout/                        # Future Magic files
    ├── xschemrc                      # Generated on first simulation/setup
    └── README.md
```

## One-time setup (inside Docker)

From the EE431 Git repository folder, unzip so the archive creates a sibling directory to `Sklansky_4bit_Adder`:

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace
unzip Sklansky_8bit_Adder_Workspace.zip
cd Sklansky_8bit_Adder/workspace
python3 scripts/setup_sky130_symbols.py
python3 scripts/configure_models.py
```

If your zip is outside this directory, provide its actual path to `unzip`. The setup script appends paths to a **project-local** `xschemrc`; it does not modify the global PDK configuration.

## Task: Check the source CircuitVerse logic (no PDK required)

**Working directory:** `Sklansky_8bit_Adder/workspace`

```bash
python3 scripts/verify_cv_logic.py
python3 scripts/verify_workspace.py
```

Expected results:

```text
PASS: 1024 independent 8-bit extension input combinations
PASS: 65536 full 8-bit logical combinations (CV extension + verified 4-bit equations)
PASS: 32 extension gates, ...
```

## Task: Open visual schematics in Xschem

**Working directory:** `Sklansky_8bit_Adder/workspace`

```bash
xschem sch/Sklansky_8bit_extension_custom_SKY130.sch
xschem sch/Sklansky_8bit_custom_SKY130.sch
xschem sch/Sklansky_8bit_tb_quick.sch
xschem sch/Sklansky_8bit_extension_tb.sch
```

`Sklansky_8bit_extension_custom_SKY130.sch` is the **exact 32-gate CV conversion** with external `G3_0` and `P3_0` inputs. `Sklansky_8bit_custom_SKY130.sch` instantiates the lower 4-bit block and the extension, providing `S0..S7`, `G7_0` (carry-out) and `P7_0`. Both have `VDD` and `GND` ports.

## Task: Run QUICK full 8-bit transistor-level verification (recommended first)

**Working directory:** `Sklansky_8bit_Adder/workspace`

```bash
bash scripts/run_simulation.sh quick
```

or the compatibility wrapper:

```bash
bash scripts/run_exhaustive.sh --quick
```

This runs `docs/quick_test_vectors.csv` in order, including boundary conditions, long carry chains and seeded random pairs. The runner:

1. Checks the package structure.
2. Fixes Xschem symbol library paths and TT model path.
3. Netlists the quick testbench into `simulation_results/`.
4. Runs ngspice (1.8 V, 100 ns per test vector).
5. Verifies driven A/B, eight sums, carry-out and group propagate.

An expected successful result is `PASS: <N> quick transistor-level vectors; ...`.

## Task: Test the EXTENSION independently (all 1,024 ten-input patterns)

**Working directory:** `Sklansky_8bit_Adder/workspace`

```bash
bash scripts/run_simulation.sh extension
```

This drives `A4..B7` plus independent `G3_0,P3_0` input sources (so it also tests unusual combinations not possible from a true four-bit prefix block). It verifies six outputs. It does **not** connect a lower 4-bit block.

## Task: FULL exhaustive 8-bit transistor-level run (65,536 patterns)

**Working directory:** `Sklansky_8bit_Adder/workspace`

```bash
bash scripts/run_simulation.sh full
```

Or:

```bash
bash scripts/run_exhaustive.sh --full
```

**Warning:** 65,536 transistor-level test vectors at 100 ns each mean about 6.55 ms of simulated time. This can be slow and generate a very large waveform file; the script is opt-in and never runs in full mode by default. For rapid functional assurance use `verify_cv_logic.py` and the quick SPICE test.

## Task: Re-check saved ngspice waveforms without rerunning simulation

**Working directory:** `Sklansky_8bit_Adder/workspace`

```bash
python3 scripts/verify_waveforms.py simulation_results/sklansky8_quick_transient.dat --mode quick
python3 scripts/verify_waveforms.py simulation_results/sklansky8_ext1024_transient.dat --mode extension
python3 scripts/verify_waveforms.py simulation_results/sklansky8_full65536_transient.dat --mode full
```

Run only the command matching the file that your prior simulation generated. The waveform checker checks both the input stimulus and output logic at 50 ns after each vector boundary; it rejects ambiguous logic voltages.

## Task: Troubleshooting

**Missing symbols?**

```bash
python3 scripts/setup_sky130_symbols.py
```

The standard `devices/ipin.sym`, `devices/opin.sym`, `devices/iopin.sym`, and `devices/lab_pin.sym` are packaged locally. The SKY130 transistor symbols are located from your installed PDK.

**Incorrect SKY130 SPICE model path?**

```bash
python3 scripts/configure_models.py /usr/local/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice
```

**Simulation failure?**

```bash
tail -n 70 simulation_results/xschem_netlist.log
tail -n 70 simulation_results/ngspice.log
```

**Regenerate or check the logic:**

```bash
python3 scripts/verify_cv_logic.py
python3 scripts/verify_workspace.py
```

## Task: Back up workspace before layout / schematic edits

From the **parent directory** `Sklansky_8bit_Adder/`:

```bash
tar -czf "workspace_backup_$(date +%Y%m%d_%H%M%S).tar.gz" workspace
```

## Notes on physical design

Magic layouts, DRC, LVS, parasitic extraction and post-layout timing are **not** part of the files supplied. Put new Magic layouts in `layout/` and check LVS against the post-conversion custom gate hierarchy before making physical-performance claims.

**Do not blindly replace the original `XOR.sch`:** this workspace already includes the previously corrected version that passed the 4-bit transistor-level test. A matching Magic layout must be validated separately.
