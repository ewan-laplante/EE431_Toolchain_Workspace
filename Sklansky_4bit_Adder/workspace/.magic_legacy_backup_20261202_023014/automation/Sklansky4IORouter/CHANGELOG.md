# v1 — First I/O-routing experiment

- Reads the verified 17-net internal routing checkpoint, validates the 22 placements and source master cell hashes.
- Routes input fanouts A0/B0 through A3/B3 and exports outputs S0, S1, S2, S3, Cout, each as Metal3 top-level ports.
- Uses Magic `port make`, `port class`, `port use`, fresh DRC, `port check`, Spice extraction and a gate/port connectivity audit.
- Saves accepted states in isolated `checkpoints/`, supports `--resume` and candidate retries, never edits the seed.
- Excludes power, full LVS, guaranteed obstacle-aware routing, or automatic optimization of existing transistor cells.
