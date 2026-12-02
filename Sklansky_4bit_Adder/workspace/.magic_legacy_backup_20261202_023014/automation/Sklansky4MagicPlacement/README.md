# 4-bit Sklansky — terminal-only Magic placement

This is **not a LogicForge plugin**. It generates a new hierarchical Magic layout for the **actual 22 gates** in the provided 4-bit CircuitVerse project. It uses your **existing, verified Magic cell files**, retaining their geometry and subcell hierarchy. It does **not** route signals or power, create top-level pins, or perform LVS on the new adder.

## Before running

Within the EE431 Docker workspace, confirm these six files are the **DRC/LVS-verified versions**:

```
Sklansky_4bit_Adder/workspace/magic/cells/
    AND.mag   OR.mag   XOR.mag   NAND.mag   NOR.mag   inverter.mag
```

In particular, you have already corrected `NAND.mag` (the one from the dedicated NAND/XOR projects, not the old lab_3 copy) and `OR.mag`. This tool **does not choose or repair cell versions**. It copies exactly what currently exists in `magic/cells/`.

The tool also requires the 4-bit Xschem top-level schematic at `sch/Sklansky_4bit_custom_SKY130.sch`, so it can cross-check the 22 CircuitVerse gates against the workspace you are actually using.

## Run inside Docker

Put this package in the workspace `magic/automation/` directory. For example, after downloading `Sklansky4MagicPlacement.zip` on your Ubuntu host, copy it to the EE431 directory shared with your container:

```bash
# Ubuntu host — adjust only if your shared checkout is somewhere else
mkdir -p ~/code/EE431/EE431_Toolchain/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation
cp ~/Downloads/Sklansky4MagicPlacement.zip ~/code/EE431/EE431_Toolchain/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation/
```

Then inside your EE431 Docker container:

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation
unzip -n Sklansky4MagicPlacement.zip
bash Sklansky4MagicPlacement/run_placement.sh
```

The program prints the location of the new run directory, such as:

```
.../workspace/magic/automation/placement_runs/placed_YYYYMMDD_HHMMSS/
    Sklansky_4bit_Placed.mag     <-- the new hierarchical layout
    placement_map.csv           <-- exact CircuitVerse label + Xschem instance + Magic instance
    placement_manifest.json     <-- source hashes, gate counts, stages, DRC status
    place_all.tcl               <-- reproducible Magic commands
    magic_placement.log         <-- Magic console output
    AND.mag OR.mag XOR.mag NAND.mag NOR.mag inverter.mag  <-- local read-only snapshots
```

Each run creates a **new** output folder. Your source `magic/cells/` files, Xschem files, and CircuitVerse project are never edited by this program.

## View your complete placement

After a successful run:

```bash
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation/placement_runs
ls -td placed_*/
cd "$(ls -td placed_*/ | head -n 1)"
grep -c '^use ' Sklansky_4bit_Placed.mag   # should print 22
grep '^use ' Sklansky_4bit_Placed.mag      # check CircuitVerse-derived instance names
column -s, -t < placement_map.csv | head -n 24
magic -rcfile /usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc Sklansky_4bit_Placed
```

The names are real Magic instance identifiers, e.g. `G0`, `P1_and_G0`, `G1_0`, `S3`. CircuitVerse labels with spaces/colons are converted to valid identifiers, and the **exact original label** is preserved in `placement_map.csv`.

Use Magic's **view** command (`v`) to fit the layout. Unexpanded subcells display their instance identifiers; use `:expand` if you want the gate's physical geometry. For routed design later, retain `placement_map.csv` to identify the matching gates and nets.

## What the generator validates

- Reads the original 4-bit `.cv` design (from workspace `original_uploads/`, otherwise the bundled copy).
- Cross-checks 22 labeled CircuitVerse gates against all 22 entries in `gate_connections.csv` (bundled if no workspace copy exists).
- Checks the top-level Xschem schematic has those same 22 gate-instance types and IDs.
- Requires all six Magic cell layouts and their direct hierarchical child layouts.
- Places 11 AND, 7 XOR, 4 OR cells in **six logic-dependency columns**, preserving the original gate labels as Magic instance names.
- Runs Magic's SKY130 full DRC on the **placed, but electrically unconnected**, top-level design.
- Checks the saved `.mag` has exactly the 22 expected unique instance names and that copied source cell layouts remain byte-identical to originals.

The default spacing is intentionally generous (150 µm between columns, 100 µm between rows) to avoid overlaps during this **initial placement**. It is not area optimized. Adjust with `--pitch-x 180 --pitch-y 120` if a particularly large cell overlaps another, or choose a different placement in a later routing step.

## Alternate commands

Generate Tcl without running Magic:

```bash
bash Sklansky4MagicPlacement/run_placement.sh --no-magic
```

Select a different CircuitVerse export or connection map:

```bash
bash Sklansky4MagicPlacement/run_placement.sh --cv /path/to/new_4bit.cv --connections /path/to/gate_connections.csv
```

Your selected `.cv`, connection CSV, and Xschem schematic must describe the **same gate instances** or the tool stops rather than silently placing an incompatible design.

## Known limitations

- This is **placement only**: no intercell signal wiring, VDD/GND routing, chip ports, power straps, extraction, timing, or full-adder LVS. Consequently, a DRC-clean placement is **not** an electrically correct adder yet.
- The tool trusts your supplied `.mag` cell library. Your previously completed **cell-level** DRC and LVS do not automatically guarantee the top-level circuit.
- Names are obtained from your original CircuitVerse design; if the current schematic has changed at the gate level, update the `.cv`/CSV mapping before running.
- Magic is only available in your EE431 Docker environment, so this package's Python source and mapping can be tested elsewhere but the actual physical `.mag` output must be created in Docker.
