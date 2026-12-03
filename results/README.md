# 16-bit Sklansky adder results

This package contains the independently verified Magic layouts for the 4-bit, 8-bit, and 16-bit adders, plus the 4-bit schematic and the 8-bit and 16-bit extension schematics with their transistor-level testbenches.

## Folder structure

| Path | Contents |
| --- | --- |
| [`4bit/`](4bit), [`8bit/`](8bit), [`16bit/`](16bit) | Each `magic/` contains the top cell and six custom masters. Each `verification/` contains the final DRC and LVS records, Netgen console log, and the layout and reference SPICE decks used for LVS. |
| [`xschem/`](xschem) | Each design folder contains the schematic, original testbench, gate hierarchy, device symbols, and original waveform checker. The 16-bit extension also includes its input-vector CSV. |
| [`simulations/`](simulations) | Three Bash launchers and their shared support files. Each run writes to a fresh directory under `simulations/outputs/`. |
| [`SOURCE_MANIFEST.txt`](SOURCE_MANIFEST.txt) | Original paths for the layouts, verification artifacts, schematics, and other copied dependencies. |

## Open a Magic layout

From `results/`, use Magic with the installed SKY130A technology. Keep the top cell beside its masters. Run the command for the desired layout.

```bash
pdk="${SKY130A_ROOT:-${PDK_ROOT:-/usr/local/share/pdk}/sky130A}"

(cd 4bit/magic && magic -rcfile "$pdk/libs.tech/magic/sky130A.magicrc" Sklansky_4bit_Power_Routed)
(cd 8bit/magic && magic -rcfile "$pdk/libs.tech/magic/sky130A.magicrc" Sklansky_8bit_Combined)
(cd 16bit/magic && magic -rcfile "$pdk/libs.tech/magic/sky130A.magicrc" Sklansky_16bit_Combined)
```

In the Magic Tcl console, run `select top cell`, `expand`, and `view` to fit the expanded layout.

## Open an Xschem schematic

From `results/`, use the shared `xschemrc` and start in the folder containing the schematic so Xschem can find its local symbols.

```bash
(cd xschem/4bit && xschem --rcfile ../xschemrc Sklansky_4bit_custom_SKY130.sch)
(cd xschem/8bit_extension && xschem --rcfile ../xschemrc Sklansky_8bit_extension_custom_SKY130.sch)
(cd xschem/16bit_extension && xschem --rcfile ../xschemrc Sklansky_16bit_extension_custom_SKY130.sch)
```

To open a testbench, use `Sklansky_4bit_tb.sch`, `Sklansky_8bit_extension_tb.sch`, or `Sklansky_16bit_extension_tb.sch` in the corresponding command. The three top schematics and testbenches are byte-for-byte copies. Each packaged `XOR.sch` uses the local `NAND.sym` in place of the old absolute path. The symbol matches the standalone NAND symbol byte for byte.

## Run the quick simulations

The launchers require Bash, Xschem, ngspice, Python 3, and an installed SKY130A ngspice model tree. They read the packaged schematics, symbols, and checkers directly. The original workspaces are only needed to audit the source copies.

From `results/`, run the following commands. From any other directory, invoke a launcher by its absolute or relative path.

```bash
./simulations/run_4bit.sh
./simulations/run_8bit_extension.sh
./simulations/run_16bit_extension.sh
```

Each run uses the SKY130A typical-typical (`tt`) corner at 1.8 V and 27 °C. The model library defaults to `/usr/local/share/pdk/sky130A/libs.tech/ngspice/sky130.lib.spice`. For another installation, set `PDK_ROOT` to the directory containing `sky130A`, `SKY130A_ROOT` to the PDK directory itself, or `SKY130_MODEL_FILE` to the full library path. The model file takes precedence over both roots. The supporting model files must remain in the installed PDK tree.

| Launcher | What the original waveform checker verifies |
| --- | --- |
| `run_4bit.sh` | All 256 A/B combinations, four sum bits, carry-out `G3_0`, and group propagate `P3_0`. |
| `run_8bit_extension.sh` | All 1,024 combinations of upper-nibble operands and lower-block signals `G3_0` and `P3_0`, plus the four upper sum bits, carry-out `G7_0`, and group propagate `P7_0`. |
| `run_16bit_extension.sh` | 256 specified upper-byte operand and carry-in vectors, eight upper sum bits, and `Cout`. The checker uses the supplied CSV. |

Each launcher prints the run path under [`simulations/outputs/`](simulations/outputs). Within the matching `4bit/`, `8bit_extension/`, or `16bit_extension/` output folder, each `run-*/` holds the artifacts produced up to that point.

- The generated testbench `.spice` and `xschem.log` capture Xschem netlisting.
- `ngspice.spice` is the batch deck with the resolved model path and a quit command after waveform export. `netlist_prep.log` records the selected model file.
- `ngspice.log` and `*_transient.dat` contain the simulation log and waveform table.
- `verification.log` contains the waveform check. `status.txt` records PASS or FAIL. The launcher returns a nonzero exit status on failure.

## Inspect DRC and LVS

Look for `INDEPENDENT_FINAL_DRC: 0` in the final Magic log and `Final result: Circuits match uniquely.` in each Netgen report. The packaged SPICE files and `netgen.log` are in the same verification directory. These files come from the existing physical verification runs.

| Physical layout | Final Magic DRC | Final Netgen LVS |
| --- | --- | --- |
| 4-bit | [0 violations](4bit/verification/magic_final.log) | [Unique match](4bit/verification/lvs_report.txt) |
| 8-bit | [0 violations](8bit/verification/magic_final.log) | [Unique match](8bit/verification/lvs_report.txt) |
| 16-bit | [0 violations](16bit/verification/drc_report.txt) | [Unique match](16bit/verification/lvs_report.txt) |

## Packaging validation

Magic loaded all three top cells and their six masters from the package. The packaged physical verification artifacts match their sources byte for byte. All three launchers passed `bash -n` and ran from `/tmp` with Xschem 3.4.4 and ngspice 39.

| Simulation | Result | Waveform samples written |
| --- | --- | --- |
| 4-bit | [PASS, 256 vectors](simulations/outputs/4bit/run-20261203T051948Z-7E5YII/verification.log) | 30,578 |
| 8-bit extension | [PASS, 1,024 vectors](simulations/outputs/8bit_extension/run-20261203T051948Z-9rZhKi/verification.log) | 149,697 |
| 16-bit extension | [PASS, 256 vectors](simulations/outputs/16bit_extension/run-20261203T051948Z-XO0lj9/verification.log) | 43,511 |

The output folders also retain early diagnostic logs. The first 4-bit and 8-bit extension attempts hit an Xschem error with in-memory undo. Using Xschem's default undo setting resolved the error.
