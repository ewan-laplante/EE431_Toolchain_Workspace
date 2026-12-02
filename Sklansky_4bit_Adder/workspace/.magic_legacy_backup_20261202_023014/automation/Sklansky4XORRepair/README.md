# Sklansky 4-bit XOR contact repair (copy-only, Magic-gated)

The last XOR preflight reported:

- XOR VDD/GND labels moved to existing conductive Metal1: **pass**.
- Existing 17 internal signal nets + 13 ports: **pass**.
- NAND_0/A remained disconnected from XOR A: **fail**.

This tool makes a *trial copy* of the XOR master, moves the two supply labels
onto the already-verified Metal1 coordinates, and adds one poly-to-local-interconnect
contact near (x=120, y=680) in the XOR's native coordinate grid. The existing
XOR A `locali` wire overlaps the NAND_0/A gate polysilicon at that location.

These candidate shapes are not known to be DRC clean until your own SKY130
Magic installation checks them. Do not copy one into the library by hand.

## Install

Unzip in your `magic/automation/` folder, then in the **EE431 Docker terminal**:

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation/Sklansky4XORRepair
SEED=../Sklansky4IORouter_v1_1/Sklansky4IORouter/runs/io_20261202_015139
bash run.sh --seed-run "$SEED"
```

You should see `PASS: isolated XOR DRC=0` followed by a full-layout check if
Magic accepts one of the trial contact shapes. The script tries up to six
shapes and rejects candidates with DRC errors, incorrect extracted NAND
connections, bad power pins, lost I/O, or unintended signal shorts.

If no candidate succeeds, don't edit the original XOR. Show the failure logs:

```bash
RUN=$(find runs -maxdepth 1 -type d -name 'repair_*' | sort | tail -n 1)
python3 -m json.tool "$RUN/repair_report.json" | head -n 100
for F in "$RUN"/candidate_*/XOR_magic.log; do
  echo "==== $F"; grep -E 'XOR_REPAIR_DRC|XOR_REPAIR_FIRST_ERROR|Error|error' "$F" | head -n 15
done
```

## On accepted candidate

The accepted file set will be at:

```
runs/repair_YYYYMMDD_HHMMSS/accepted/
  Sklansky_4bit_IO_Routed_XOR_Repaired.mag
  XOR.mag
  AND.mag, OR.mag, NAND.mag, NOR.mag, inverter.mag
  full_signal_check.spice
  xor_extracted.spice
```

**Do not separate the accepted top-level layout from its corrected `XOR.mag`.**
The top-level `.mag` file itself does not change, but the referenced master does.

View with:

```bash
cd "$RUN/accepted"
magic -rcfile /usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc Sklansky_4bit_IO_Routed_XOR_Repaired
```

This repairs the XOR master only. **It does not route global VDD/GND, resolve
supplies for every other gate, or perform full-adder Netgen LVS.**

## Diagnostic safety

- The original completed I/O run is read-only to the script.
- All candidate work happens under a timestamped `runs/repair_*` directory.
- Only a candidate passing isolated XOR DRC, extracted XOR NAND topology,
  extracted XOR power nodes, full 22-gate layout DRC, and preservation of 17
  internal nets + all 13 top-level signals is marked accepted.
- The script verifies the original XOR and top-level run files were not changed.
- Uses only copied *.mag cell files; the installed SKY130 technology file is untouched.

Run local Python-only tests (these do not substitute for Magic):

```bash
python3 -m unittest discover -s tests -v
```
