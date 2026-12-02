# Sklansky4 XOR Preflight — supply AND four-NAND logic audit

This package is **not a power router, NOR a complete XOR repair**. Your successful signal routing has 17/17 internal nets, 8/8 input ports, and 5/5 output ports. This package diagnoses why the source XOR's `VDD` and `GND` ports appear on the non-conductive `space` layer, and tests a **copy-only** correction. It never overwrites your original layout or six master cell files.

## Run inside EE431 Docker

Copy `Sklansky4XORPreflight.zip` into `magic/automation`, then:

```sh
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation
unzip -n Sklansky4XORPreflight.zip
cd Sklansky4XORPreflight
SEED=../Sklansky4IORouter_v1_1/Sklansky4IORouter/runs/io_20261202_015139
ls -lh "$SEED/Sklansky_4bit_IO_Routed.mag"
bash run.sh --seed-run "$SEED"
```

The tool creates `runs/preflight_YYYYMMDD_HHMMSS/original/` and `corrected/`, each containing their own complete copy of the 22-gate layout and six `.mag` cell files. The **only modification** is to `corrected/XOR.mag`, replacing two power `rlabel space ...` entries with labels on existing, top-level `metal1` rectangles:

- `VDD`: local XOR coordinates `(1250, 2750)` Magic file units.
- `GND`: local XOR coordinates `(1300, -1000)` Magic file units.

Neither top-level gate placement nor wiring changes. Both copies undergo fresh Magic full DRC and `ext2spice lvs` extraction. The tool checks: original 17 signal nets, all 13 external I/O ports, the 22 gate instances, whether the XOR subcircuit exposes VDD/GND, and whether the four NANDs have both valid power connections **and the canonical four-NAND XOR logic connections**. These assertions are extracted-netlist checks, not full LVS against Xschem.

See `runs/preflight_*/power_report.json` for complete diagnostics. It may report `XOR_POWER_ACCESS_INCOMPLETE` if any of the existing NAND power rails are disconnected; in that case, inspect the individual NAND power nodes before drawing global rails.

**Do not copy corrected/XOR.mag back over your original verified XOR.mag yet.** Once this preflight passes, build the global power router from the corrected isolated checkpoint, and verify all 22 cell power connections and top-level VDD/GND ports before whole-adder LVS.

Optional non-Magic preparation:

```sh
bash run.sh --seed-run "$SEED" --prepare-only
```

Local unit tests:

```sh
python3 -m unittest discover -s tests -v
```

## IMPORTANT: known internal logic issue

In the user's original extraction, `XNAND_0` has node `NAND_0/A` on its A pin while `XNAND_1` has node `A`. This suggests an electrical open on NAND_0/A. The preflight reports this problem explicitly under `corrected_xor_logic.issues`. **Relabeling supplies alone cannot fix it.** A real legal conductive path must connect NAND_0/A to the existing XOR A net, followed by independent DRC and extraction/LVS. The program does **not** automatically paint a guessed poly contact, and returns nonzero while this error remains. This is deliberate protection against a false success report.

Expected correct NAND signal connections:

```text
NAND_0 A B t
NAND_1 A t u
NAND_2 t B v
NAND_3 u v Y
```

Even if the preflight manages to expose supply ports, the corrected copy must **not** be promoted as a verified XOR until the signal input open is repaired and the power rail checks pass.
