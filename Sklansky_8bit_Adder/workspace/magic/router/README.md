# 8-bit extension signal, I/O and power router

`route_8bit.py` is invoked automatically by `verification/pipeline.py`. It starts from the **preserved** lower 4-bit layout plus 32 newly placed extension gates; it does not route any of the 17 lower signal nets or the 44 lower supply pins again.

The full 54-gate graph, derived from two CSVs and cross-checked against Xschem, contains **45 driven multi-terminal nets**. Seventeen are already routed in the lower block; this runner connects the other **28** (26 extension local routes and two lower-to-upper crossings `G3_0`/`P3_0`). It then adds **14** new I/O ports (8 upper operand inputs and 6 upper sum/group outputs), connects upper power to lower power and adds **64** supply taps for 32 extension gates.

For compatibility with the original, DRC-tested 4-bit gate cells, Metal1-to-Metal3 signal escapes use the original routing recipe (via1, Metal2 branches, via2, Metal3 trunks). Upper supply taps use Metal1/2/3 to Metal4 via-stack branches. The ground network is bridged over the existing VDD Metal4 network by Metal5/via4; the extension GND bus is located beyond the far-right extension gate. All geometry is a **candidate until Magic full DRC and fresh extraction pass**.

Every candidate is created as `Sklansky_8bit_Candidate.mag`, separately audited, and copied to `Sklansky_8bit_Combined.mag` only upon success. Individual checkpoints, the latest accepted layout, DRC logs, extracted SPICE and `routing_progress.json` are saved in the run directory. **Neither 4-bit source geometry nor user masters are overwritten.**

Full automated run from workspace root:

```bash
python3 magic/verification/pipeline.py
```

If all configured candidates for any net/port/tap fail, it stops **without claiming that routing is complete**. Read `magic/verification/runs/eight_*/routing_progress.json` and the candidate logs to find the exact failing route. The same pipeline accepts `--resume` to continue from an accepted checkpoint after increasing candidate search bounds or fixing the routing code. This is an automated internal rollback process, not a request to route manually stage by stage.

No DRC/LVS result is assumed. The full-chip Netgen comparison occurs in the verification stage.
