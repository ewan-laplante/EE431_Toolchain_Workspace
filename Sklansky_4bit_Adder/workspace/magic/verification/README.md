# Verification and end-to-end reproducibility

This is the entrypoint for the *entire* clean Magic flow. It does not use any
old `magic/automation` code or saved routing checkpoint.

## Import the real reference once

```bash
python3 verification/prepare_reference.py ../simulation_results/Sklansky_4bit_tb.spice
```

This saves a **self-contained, LVS-only reference** at
`verification/reference/Sklansky4_reference_aligned.spice`. It extracts the
original subcircuits and aligns only the external interface: `G3_0 -> Cout`
and removes the unused top-level `P3_0` port (not the internal net).
The user's original SPICE and Xschem files remain untouched.

## Verify from only this tree

```bash
python3 verification/pipeline.py --preflight
python3 verification/pipeline.py
```

`--preflight` checks the six exact master hashes, internal reference sources,
and the imported LVS top interface. It **does not invoke Magic**.
The full command starts from scratch, runs placement, internal signals, I/O,
power, independently extracts the final netlist, and runs Netgen LVS.

Find results and per-stage logs in:

```text
verification/runs/clean_<timestamp>/
  reproduction_report.json
  placer.log
  internal.log
  io.log
  power.log
  placement/
  stages/
  xor_master_audit/
  final_lvs/
    Sklansky_4bit_Power_Routed.mag
    Sklansky4_layout_lvs.spice
    Sklansky4_reference_aligned.spice
    magic_final.log
    netgen.log
    lvs_report.txt
```

Only `status=PASS_DRC_0_LVS_ALIGNED_REFERENCE` certifies this reproducibility
test. `activate.py` will refuse to replace old workspace directories unless a
full test has achieved that status.

To scan the 8-/16-bit workspaces for the *exact known-old* XOR master:

```bash
python3 verification/sync_xor.py /home/ee431/workspace/EE431_Toolchain_Workspace
```

The scan is read-only. Use `--apply` to back up and replace matching stale
copies, then rerun DRC/LVS for the affected designs.
