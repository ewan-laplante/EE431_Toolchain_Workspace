# v1.1 — Magic baseline port-check compatibility fix

- Fixes an early exit where the Magic baseline had `exit: 0`, `drc: 0`, and `extracted: True` but Python recorded `port_check_errors: None` because Magic 8.3 returned an empty string from `port check` before any top-level ports existed.
- Traps `port check` Tcl errors explicitly. Normalizes a successful empty result to integer zero, and fails closed for errors or nonnumeric results.
- Retains the existing physical `.mag` port declaration check, extracted SPICE port uniqueness checks, 17 internal-net signal audit, and rollback on rejected routes.
- Existing `runs/io_*` directories can be resumed after replacing the code.
- No changes to source Magic cells, placement, netlist, or routing geometry.

# v1 — First I/O-routing experiment

- Reads the verified 17-net internal routing checkpoint, validates the 22 placements and source master cell hashes.
- Routes input fanouts A0/B0 through A3/B3 and exports outputs S0, S1, S2, S3, Cout, each as Metal3 top-level ports.
- Uses Magic `port make`, `port class`, `port use`, fresh DRC, `port check`, Spice extraction and a gate/port connectivity audit.
- Saves accepted states in isolated `checkpoints/`, supports `--resume` and candidate retries, never edits the seed.
- Excludes power, full LVS, guaranteed obstacle-aware routing, or automatic optimization of existing transistor cells.
