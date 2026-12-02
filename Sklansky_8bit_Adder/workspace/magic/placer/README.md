# 8-bit extension placer

`place_extension.py` validates the **32 original extension Xschem symbols**, including each output wire label, against `reference/upper_gate_connections.csv`. It also requires that the full 8-bit schematic instantiate both original lower and extension hierarchy blocks.

It reads the **actual** user's copied 4-bit physical layout from `magic/blocks/lower4/Sklansky_4bit_Power_Routed.mag`, verifies the 22 original named gates, copies that layout to a *new* run folder, and places 32 additional gates to its right. The lower block is never placed again, flattened, rerouted, or overwritten. Any top-level `Cout` label is converted to a nonport `G3_0` label **only in the working copy**; its conductor does not change.

Gate source information comes from the extension CSV and is independently cross-checked against the actual Xschem schematic. It is not inferred from a new combined CSV. The original combined schematic and lower CSV are also bundled for auditing.

The normal command is the full `python3 magic/verification/pipeline.py` from workspace root. For standalone diagnostic placement (not routing or LVS):

```bash
python3 magic/placer/place_extension.py --workspace . --output /tmp/upper8_placement_test
```

`--prepare` only generates the new top-level work-copy, Tcl script, CSV and manifest; it does not call Magic. Never treat a `--prepare` result as DRC or LVS.

The placer writes `placement_map.csv`, `place_extension.tcl`, `placement_manifest.json`, and the new `Sklansky_8bit_Combined.mag`. The full pipeline creates a unique output directory per invocation.
