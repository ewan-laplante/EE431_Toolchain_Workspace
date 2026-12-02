# 8-bit Sklansky Magic physical workflow

This package extends the *copied, previously DRC/LVS-verified 4-bit Magic layout* with the 32-gate upper 8-bit extension. It **does not** rebuild or reroute the 4-bit block.

## Project requirements

Run inside the EE431 Docker container with `magic`, `netgen`, `xschem` and the SKY130A PDK installed. Work from the 8-bit project's `workspace/` directory, where `sch/`, `docs/`, and `magic/` already exist.

The lower physical source must already have been copied to:

```text
magic/blocks/lower4/Sklansky_4bit_Power_Routed.mag
magic/blocks/lower4/AND.mag
magic/blocks/lower4/OR.mag
magic/blocks/lower4/XOR.mag
magic/blocks/lower4/NAND.mag
magic/blocks/lower4/NOR.mag
magic/blocks/lower4/inverter.mag
```

All six cells must also exist at `magic/cells/`; both copies must have identical SHA256 hashes. `XOR.mag` must be the contact- and power-label-repaired master (`87f14387af3b...`). The lower4 layout must have all 15 original top ports and the existing VDD/GND bus coordinates from the verified 4-bit flow.

## Installation

The ZIP contains exactly these new runtime folders under `magic/`:

```text
magic/
  placer/           # 8-bit Xschem/CSV validation and 32-gate placement
  router/           # existing lower block retained; upper nets, IO and power routed
  verification/     # full orchestration, source reference and independent DRC/LVS
```

From the 8-bit workspace:

```bash
unzip -n Sklansky8FullWorkflow.zip
python3 magic/verification/pipeline.py --preflight
python3 magic/verification/pipeline.py
```

**The second command executes the complete flow.** You do not need to run the placer, net router, or power router individually. The router does perform candidate-level tests and checkpointing internally to reject bad routes safely.

To resume a stopped run after reviewing the detailed failure and updating the routing search, use:

```bash
python3 magic/verification/pipeline.py --resume magic/verification/runs/eight_<timestamp>
```

If an existing Xschem-generated SPICE reference is required instead of netlisting the bundled full testbench, add `--reference /absolute/path/to/fresh/full_8bit.spice` on the first invocation. It must define the original 8-bit top, lower block, upper extension, and all six custom gate subcircuits.

## What the run builds

- Copies the existing routed 4-bit block to an isolated run directory; its 22 gates and routing remain intact.
- Converts **only in the copied 8-bit run** the exported `Cout` port into the internal `G3_0` signal.
- Places **32 new upper gates** according to the extension CSV, verified against their corresponding Xschem gates.
- Routes **28 additional driven signal nets** (including `G3_0` and the previously internal `P3_0`). Existing 17 lower-block routes are retained.
- Adds **8 new input ports and 6 output ports** to the original 8 low input and 4 low sum ports. The final 8-bit top has 16 operands, 8 sums, `G7_0`, `P7_0`, VDD and GND.
- Ties upper VDD/GND rails into the **existing 4-bit power network**, then makes **64 new upper supply taps**; the 44 lower taps are left untouched.
- Independently reruns full Magic DRC, extracts SPICE, then executes Netgen LVS against the **unaltered complete 8-bit Xschem interface**.

A successful run prints `PASS_DRC_0_FULL_8BIT_XSCHEM_LVS` and writes the final Magic layout, SPICE, and LVS report to:

```text
magic/verification/runs/eight_<timestamp>/final_lvs/
```

### Critical safety/status notes

**This 8-bit package has been source-checked and Python-unit-tested, but NOT run through Magic/Netgen on the user's actual routed 4-bit layout here.** A complete DRC/LVS PASS is not yet established. If a candidate fails its geometry, extracted connectivity, or DRC checks, the automation stops and preserves the last accepted checkpoint, logs, and originals. It never invents an LVS pass.

The original 4-bit project and the 8-bit project's `magic/blocks/lower4/` are not modified. Do not delete a previously verified run until the new 8-bit pipeline proves successful.

See `placer/README.md`, `router/README.md`, and `verification/README.md` for details.
