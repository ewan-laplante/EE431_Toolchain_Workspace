# Sklansky_16bit_custom_SKY130

Source: xschem. Placement uses the normalized connectivity.

Run `./scripts/run_eda.sh --stage all` from this workspace. The stage choices are `route`, `verify`, `simulate`, and `all`. Set `PDK_ROOT` to the directory containing sky130A when needed. Set `LOGICFORGE_APP_DIR` after moving this workspace.

- `sch/` holds uploaded Xschem sources.
- `netlists/reference.spice` is the schematic or CircuitVerse reference.
- `connectivity.json` and `cell-mappings.json` record ports, nets and physical bindings.
- `magic/` contains masters, layout, placement, route Tcl, checkpoints and verification evidence.
- `simulation/` contains vectors, deck, waveform and verification results.
- `eda-status.json` records placement, routing, DRC, extraction, connectivity, LVS and simulation separately.
