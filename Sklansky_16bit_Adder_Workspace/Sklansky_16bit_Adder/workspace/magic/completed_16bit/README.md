# Verified 16-bit Sklansky adder

`Sklansky_16bit_Combined.mag` is the top cell. Keep it in the same directory as its six custom gate masters, `AND.mag`, `NAND.mag`, `NOR.mag`, `OR.mag`, `XOR.mag`, and `inverter.mag`.

The final run verified 129 gates, 67 additional internal connections, 25 additional I/O connections, and 150 additional physical power straps. [Magic full-chip DRC](drc_report.txt) reported zero violations. [Netgen LVS](lvs_report.txt) reported a unique match against the [Xschem reference netlist](Sklansky16_original_Xschem_LVS.spice).

## Open the layout

Run these commands from the project workspace. Set `SKY130A_ROOT` to your installed SKY130A PDK directory if it differs from the default below.

```sh
cd magic/completed_16bit
magic -rcfile "${SKY130A_ROOT:-/usr/local/share/pdk/sky130A}/libs.tech/magic/sky130A.magicrc" \
  Sklansky_16bit_Combined
```

In the Magic Tcl console, run `select top cell`, `expand`, and `view` to fit the expanded design in the window.

## Independently run full-chip DRC and LVS

Run this block from `magic/completed_16bit/` with Magic, Netgen, and the SKY130A PDK installed. It copies the layout hierarchy to a temporary directory and writes the new extraction and reports there.

```bash
(
  set -euo pipefail
  pdk="${SKY130A_ROOT:-/usr/local/share/pdk/sky130A}"
  reference="${SKLANSKY_LVS_REFERENCE:-$PWD/Sklansky16_original_Xschem_LVS.spice}"
  check_dir="$(mktemp -d /tmp/sklansky16-verify.XXXXXX)"
  cp ./*.mag "$check_dir/"
  cd "$check_dir"
  printf 'Verification directory: %s\n' "$check_dir"

  magic -dnull -noconsole -rcfile "$pdk/libs.tech/magic/sky130A.magicrc" \
    >magic_drc.log 2>&1 <<'TCL'
load Sklansky_16bit_Combined
select top cell
expand
drc style drc(full)
box values -500um -200um 8200um 2900um
drc check
drc catchup
set violations [drc list count total]
puts "INDEPENDENT_FINAL_DRC: $violations"
if {$violations != 0} {exit 1}
extract all
ext2spice lvs
ext2spice -o Sklansky16_layout_lvs.spice
quit -noprompt
TCL

  grep -Fx 'INDEPENDENT_FINAL_DRC: 0' magic_drc.log
  test -s Sklansky16_layout_lvs.spice
  netgen -batch lvs \
    'Sklansky16_layout_lvs.spice Sklansky_16bit_Combined' \
    "$reference Sklansky_16bit_custom_SKY130" \
    "$pdk/libs.tech/netgen/sky130A_setup.tcl" lvs_report.txt >netgen.log 2>&1
  grep -Fx 'Final result: Circuits match uniquely.' lvs_report.txt
)
```

To verify with a freshly generated schematic reference, run the following from the project workspace with Xschem installed. The helper netlists the original `sch/Sklansky_16bit_custom_SKY130.sch` hierarchy through `sch/Sklansky_16bit_tb_quick.sch`. Then change to `magic/completed_16bit/` and run the verification block above in the same shell.

```bash
reference_dir="$(mktemp -d /tmp/sklansky16-reference.XXXXXX)"
SKLANSKY_LVS_REFERENCE="$(
  PYTHONPATH=magic/pnr16 python3 -B -c \
    'from pathlib import Path; import sys; from pipeline_16bit import reference_from_xschem; print(reference_from_xschem(Path(sys.argv[1])))' \
    "$reference_dir"
)"
export SKLANSKY_LVS_REFERENCE
```
