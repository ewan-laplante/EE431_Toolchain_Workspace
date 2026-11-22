# 4-bit Sklansky adder + exhaustive SKY130 transistor-level testbench

## What changed

- `Sklansky_4bit_custom_SKY130.sym` **NEW**: reusable symbol with 8 input pins (`A0`, `B0`, ... `A3`, `B3`), 4 sum outputs (`S0`...`S3`), `G3_0` (carry-out), `P3_0` (group propagate), `VDD`, and `GND` (16 pins in total).
- `Sklansky_4bit_custom_SKY130.sch` **UPDATED**: adds only the two power `iopin` symbols to the original 22-gate schematic. The custom gate transistor designs and datapath have not been changed.
- `Sklansky_4bit_tb.sch` **NEW**: visual testbench with the instantiated adder, 8 independent PULSE sources, a 1.8 V supply, and an ngspice simulation-commands symbol. Input waveforms cover every `A` and `B` in 0–15 (256 combinations).
- `TB_VSOURCE.sym`, `TB_SPICE_COMMANDS.sym`: small local helper symbols for SPICE voltages and simulation commands. These avoid relying on additional `devices/vsource.sym` and `devices/code_shown.sym` paths (the project already uses `devices/lab_pin.sym`).
- `configure_models.py`, `run_exhaustive.sh`, `verify_waveforms.py`: find your SKY130 model, netlist, simulate, and automatically compare results against all 256 expected cases.

The original AND, OR, XOR, NAND, NOR, and inverter cells are included **from your uploads**. No replacement transistor implementations were made.

## Install into your existing workspace

Extract the ZIP so its `.sch`, `.sym`, `.py`, and `.sh` files sit next to your existing `AND.sch` and `Sklansky_4bit_custom_SKY130.sch`. Allow the adder schematic to be overwritten (the only design change is the external VDD/GND ports). If you previously created `devices/` and local `lab_pin.sym` files to fix missing symbols, **keep them**; the package does not replace or delete these.

## Open schematics

```bash
xschem Sklansky_4bit_custom_SKY130.sym
xschem Sklansky_4bit_tb.sch
```

Make sure the testbench draws an adder block, with 8 pulsed input sources and a 1.8 V power source.

## Simulate all input combinations and check outputs automatically

```bash
bash run_exhaustive.sh
```

The script first runs `configure_models.py`. Most containers use a model library under `.../sky130A/libs.tech/ngspice/sky130.lib.spice`. If auto-detection fails, pass an explicit model library path:

```bash
bash run_exhaustive.sh /your/sky130A/libs.tech/ngspice/sky130.lib.spice
```

The script uses headless Xschem to generate the SPICE netlist in `simulation_results/`, runs `ngspice -b`, and reads `simulation_results/sklansky4_transient.dat`. It then checks each expected input combination at the midpoint of a 50 ns vector window. If the results match:

```text
PASS: all 256 A/B input combinations; all four sums, carry-out G3_0, and P3_0
```

- A and B are 4-bit, unsigned, no carry-in. A = `i & 15`, B = `(i >> 4) & 15` for i=0...255.
- Sum must be `(A+B) & 15`.
- Carry-out `G3_0` must be `(A+B) >> 4`.
- Group propagate `P3_0` must be `1` iff `(A XOR B) = 0b1111`.
- Input/output threshold = 0.9 V; samples in the 0.45–1.35 V gray zone are marked ambiguous.
- PULSE sources use 100 ps edges and staggered periods. 50 ns/vector allows logic to settle before verification at +25 ns. If the transistor-level adder is unusually slow, increase this time window consistently in testbench and checker.

### Key output files

- `simulation_results/Sklansky_4bit_tb.spice`: hierarchical netlist
- `simulation_results/ngspice.log`: simulator log
- `simulation_results/sklansky4_transient.dat`: waveform table

**Xschem / ngspice / SKY130 were not installed in the packaging environment, so transistor-level simulation has NOT been run here.** The generated files passed local structural checks. For electrical correctness, inspect the SPICE netlist and run the supplied bench in your EE431 container.

## Power and PDK note

The original exported logic schematic contained wires named `VDD` and `GND`, but did not expose them as ports. The new adder symbol has explicit VDD and GND pins, and the updated `.sch` has matching Xschem `iopin` ports. The testbench connects GND to the SPICE reference node `0` and supplies 1.8 V to VDD. Model config relies on the SKY130A TT corner and your existing sky130_fd_pr transistor symbol setup.

## Earlier package notes

# 4-bit Sklansky adder - Xschem / SKY130 custom-cell workspace

This ZIP contains the **4-bit** Sklansky prefix adder converted from the supplied CircuitVerse `.cv` project and all six **user-supplied** custom transistor-level cells. No substitute transistor cells are used. The schematic is editable in Xschem.

## Extract and open

Extract the ZIP into your preferred Xschem workspace. From a terminal:

```bash
cd /path/to/Sklansky_4bit_workspace
python3 verify_package.py
xschem Sklansky_4bit_custom_SKY130.sch
```

In Xschem, press `f` to fit the schematic on screen. Select an AND / OR / XOR instance and press `e` to view its custom gate schematic. These gates themselves refer to local NAND, NOR, and Inverter cells as supplied by you.

## Files

- `Sklansky_4bit_custom_SKY130.sch`: editable visual 4-bit adder with the 22 AND/OR/XOR gate instances and six outputs.
- `AND.sch/.sym`, `OR.sch/.sym`, `XOR.sch/.sym`: your custom logic cells, with portable connection fixes.
- `NAND.sch/.sym`, `NOR.sch/.sym`, `Inverter.sch/.sym`: **your own uploaded** transistor-level gate cells; not generated replacements.
- `gate_connections.csv`: connection listing for the converted adder.
- `verify_package.py`: structural checks for missing symbols, pin names, and connectivity count.
- `original_uploads/`: all 13 provided source files untouched, including CircuitVerse and all six gate schematic/symbol pairs.

## Portable adjustments in the working copies

1. `AND.sch`, `OR.sch`, and `XOR.sch` use local `NAND.sym`, `NOR.sym`, and `Inverter.sym` instead of the original absolute `/home/ee431/workspace/...` symbol paths.
2. All six working gate schematics use `devices/ipin.sym`, `devices/opin.sym`, `devices/iopin.sym` for Xschem's built-in ports.
3. All six gate symbols declare Xschem subcircuits, and their pin order/`spice_pin` numbers match the corresponding schematic port declaration order. Their actual pin locations and drawing geometry were preserved.
4. Existing AND.sch ground labels `xxx` were changed to `GND`; the OR.sch upper supply rail label was corrected from `GND` to `VDD`.
5. NAND.sch input B net labels `xxx` changed to `B`; NOR.sch output net labels `xxx` changed to `Y`. No transistor devices were replaced and transistor sizes were preserved.

You can compare the working copies with originals under `original_uploads/`.

## Inputs and outputs

- Inputs: `A0...A3`, `B0...B3` (no external carry input; the total carry-in is zero).
- Outputs: `S0...S3`, `G3_0` (carry-out), and `P3_0` (four-bit group propagate).
- Power rails for the custom gates: `VDD` and `GND`.

## Verification and what remains

`python3 verify_package.py` checks local hierarchy symbol references, cell port names and order, presence of 22 gates, and source-file contents. The adder logic was checked previously at the gate level against all 256 possible 4-bit input combinations. However, this package has **not been verified by running Xschem, ngspice, DRC, or LVS** here. The true transistor-level electrical behavior is therefore not established by the script alone.

**Environment requirements:** You need your locally installed Xschem, the SKY130 PDK symbols and device models (`sky130_fd_pr`), and the corresponding PDK model include and ngspice simulation setup. Supply/input stimulus, simulation testbench, and Magic physical layouts were not provided and are not included. Check supply rails and SPICE netlists before simulating.

This project is **4-bit**, not the 8-bit or 16-bit design discussed earlier. The rest of the larger prefix network would require the larger CircuitVerse sources or a separate schematic expansion.
