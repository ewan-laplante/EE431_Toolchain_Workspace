# Placer

`place_4bit.py` is the original verified 22-instance CircuitVerse-to-Magic
placer. `reference/` includes the 4-bit `.cv`, gate connection mapping, and
matching Xschem `.sch` needed for source validation. The six .mag master cells
are taken from the sibling `../cells/` directory.

Run the complete flow from the Magic root:

```bash
python3 verification/pipeline.py
```

The pipeline creates a temporary scratch workspace and invokes the placer with
an explicit output directory. To run the placer by itself:

```bash
python3 placer/place_4bit.py --workspace /path/to/workspace/with/sch_and_magic_cells \
  --cv placer/reference/4bit_sklansky.cv \
  --connections placer/reference/gate_connections.csv \
  --output-dir /new/empty/placement_directory
```

The standalone command's `--workspace` flag follows the placer's existing
`sch/` and `magic/cells/` convention. The integrated pipeline creates this
scratch workspace automatically, so no outside schematic folders are needed.

Output: `Sklansky_4bit_Placed.mag`, `placement_map.csv`, `place_all.tcl`,
`placement_manifest.json`, copied master `.mag` files, and Magic log.

The placer alone does **not** create signal or power wiring.
