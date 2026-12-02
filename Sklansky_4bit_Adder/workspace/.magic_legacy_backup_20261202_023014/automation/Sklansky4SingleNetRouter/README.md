# Sklansky 4-bit | terminal routing experiment (one net)

This is a **physical routing experiment**, not a completed autorouter. It is separate from LogicForge and from Magic's legacy `route` command, which crashed on this SKY130 setup because its technology file has no configured legacy routing layers.

## Contents

- `input/Sklansky_4bit_Placed.mag`: your saved 22-instance placement, original CircuitVerse-derived names intact.
- `input/placement_map.csv`: actual gate names, stages, position, and Xschem mapping.
- `input/{AND,OR,XOR,NAND,NOR,inverter}.mag`: the exact Magic layout contents recovered from the file you supplied, including the corrected OR and NAND used by XOR.
- `input/gate_connections.csv`: CircuitVerse/Xschem gate connectivity used by the earlier generator.
- `route_one.py`: computes physical pin access points and creates Magic Tcl for **one** internal signal net.
- `run.sh`: terminal launcher.
- `runs/`: created by the program on each invocation; it does not overwrite previous runs.

The source data contains 22 gate instances, 25 multi-terminal signal nets, and 61 corresponding gate terminals. The five output-only nets and external IO and power networks are not covered.

## In the EE431 Docker terminal

Extract the ZIP in any writable directory, ideally the existing 4-bit `magic/automation` directory, then:

```bash
cd Sklansky4SingleNetRouter
bash run.sh G0 --prepare
bash run.sh G0 --execute
```

The first call creates a safe dry-run: `runs/trial_*/route_one.tcl` and `route_report.json`. No Magic executable is needed. The second call runs Magic headless with the installed SKY130A RC file, paints a **new top-level** route trial, and checks `drc(full)`. The program does **not** write to the original `.mag` files.

Typical outputs:

- `Sklansky_4bit_Placed_G0_Trial.mag` (only if Magic saved it)
- `magic.log`
- `route_report.json`
- `route_one.tcl`
- copies of the original cell layouts, placement and mapping.

Review the last trial:

```bash
R=$(find runs -maxdepth 1 -type d -name 'trial_*' | sort | tail -n 1)
echo "$R"
grep -E 'PHYSICAL_ROUTE_|DRC|Error' "$R/magic.log" | tail -n 30
```

If the layout saved, you can open it:

```bash
cd "$R"
magic -rcfile /usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc Sklansky_4bit_Placed_G0_Trial
```

In Magic, navigate to an error with `:drc find 1`, `:findbox zoom`, `:drc why`.

## What this actually attempts

`G0` is the three-terminal net:

```
G0/Y           (AND output, local interconnect)
P1_and_G0/B    (AND input, poly)
S1/B           (XOR input, poly)
```

The program transforms terminal coordinates from the source cell to the placed adder, paints trial pin-access contacts (poly-to-LI-to-M1-to-M2, where needed), connects branches on Metal2, and connects them using a Metal3 trunk with Metal2/Metal3 vias. It deliberately uses **only one net** to avoid other-net shorts while testing contact geometry. Another internal net can be selected with `bash run.sh P1 --execute`, but each run is independent, not cumulative.

## Important limitations

- **The proposed pin-access stacks are experimental**. They have not been run through a real Magic executable in this package-building environment. Some contacts may violate SKY130 rules or connect incorrectly. Trust DRC and extracted connectivity, not just a saved `.mag`.
- Even DRC=0 does **not** prove physical connectivity. A separate extracted-netlist/netgen check is required before declaring G0 connected.
- It does not route all 25 nets, add primary I/O pins, distribute VDD/GND, or establish full-adder LVS. In particular, the XOR cell's VDD/GND labels remain on `space` in the supplied layout; those are not reliable conductive supply access points.
- If you edit a source cell after generating this ZIP, use `python3 route_one.py --input /path/to/new/placement --net G0` with an updated, internally consistent snapshot. The bundled inputs are preserved exactly.
- A future multi-net router needs obstacle awareness and DRC-safe pin access, not merely repeated single-net runs. Do not merge separate test layouts blindly.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

These check input identity, gate-to-net mapping, coordinate transformations, signal layer choices, and generated Tcl. They cannot substitute for Magic DRC or LVS.
