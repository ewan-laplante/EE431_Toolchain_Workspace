# Router

The router is one top-level folder with three independently tested stages:

- `internal/route_batch.py`: all **17** internally driven signal nets.
- `io/route_io.py`: eight inputs and five output ports.
- `power/route_power.py`: **44** VDD/GND gate connections and power ports.

`xor_checks/` contains extraction-based verification of the corrected XOR
four-NAND logic and supplies. The actual XOR master is in `../cells/XOR.mag`.
It is not rewritten by the router.

Run everything (including a new placement and final LVS):

```bash
python3 verification/pipeline.py
```

The `verification/pipeline.py` command builds independent per-run input
snapshots under `verification/runs/clean_*/stages/`. The route scripts insist
on matching input hashes and save checkpointed trial layouts; failed candidates
cannot replace an accepted route. Scripts are in this folder so the old
`magic/automation/Sklansky4*` folders are NOT needed.

The algorithm is adaptive trial-and-check using Metal2/3 signal paths and
Metal4 global supply rails, verified by fresh Magic DRC/extraction. It is **not**
a general automatic placement-and-routing tool for arbitrary designs.

All 44 supply taps and 13 I/O ports must pass for this flow to advance to LVS.
