# Independent 8-bit verification and one-command workflow

Run from the 8-bit workspace root (inside EE431 Docker):

```bash
python3 magic/verification/pipeline.py --preflight
python3 magic/verification/pipeline.py
```

The second command performs: fresh Xschem testbench netlisting (`sch/Sklansky_8bit_tb_full.sch`) -> 8-bit extension placement -> 28 internal signal routes -> 14 new external I/O signal ports -> extension power network and 64 taps -> final independent Magic DRC and extraction -> original-interface full 8-bit Netgen LVS.

Expected final message **only if everything actually passed**:

```text
SUCCESS: PASS_DRC_0_FULL_8BIT_XSCHEM_LVS
FINAL NETGEN: Circuits match uniquely.
```

Run artifacts are saved under `magic/verification/runs/eight_<timestamp>/`, including `placement_manifest.json`, `routing_progress.json`, `reference/reference_origin.json`, and the final `final_lvs/Sklansky_8bit_Combined.mag`, `final_lvs/Sklansky8_layout_lvs.spice`, `final_lvs/lvs_report.txt`, `final_lvs/magic_final.log`.

The **original** schematic interface is preserved (16 inputs, S0..S7, G7_0, P7_0, VDD, GND). No 4-bit `Cout`/`P3_0` interface alignment is applied to the 8-bit Xschem LVS reference. The two inter-block signals remain internal to the completed 8-bit adder.

The script checks that the source Xschem and extension CSV hashes match the validated bundle, both copies of six gate masters match, the repaired XOR SHA256 matches, and the lower 4-bit physical layout has the expected named gates and power ports. It rejects a change rather than guessing which variant is authoritative.

### Quick saved-result inspection

```bash
RUN=$(find magic/verification/runs -maxdepth 1 -type d -name 'eight_*' | sort | tail -n 1)
grep 'INDEPENDENT_FINAL_DRC:' "$RUN/final_lvs/magic_final.log"
grep 'Final result:' "$RUN/final_lvs/lvs_report.txt"
```

To inspect the completed physical layout graphically:

```bash
cd "$RUN/final_lvs"
magic -rcfile /usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc Sklansky_8bit_Combined.mag
```

If the 8-bit automation stops, do not assume it is verified; inspect `routing_progress.json`, the named Magic logs and the last accepted checkpoint. To continue with the same source set after addressing the issue:

```bash
python3 magic/verification/pipeline.py --resume magic/verification/runs/eight_<timestamp>
```

This workflow intentionally stops at LVS (no GDS, post-layout PEX, timing or tapeout signoff).
