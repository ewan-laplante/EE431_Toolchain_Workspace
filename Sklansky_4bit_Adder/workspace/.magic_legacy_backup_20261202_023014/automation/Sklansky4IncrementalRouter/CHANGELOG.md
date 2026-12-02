# Incremental routing — first experimental release

- Included the exact user-provided 22-gate placement and six hierarchical Magic cells, plus Magic netlist.
- Reuses preverified G0 `.mag` after an independent fresh DRC/extraction audit.
- Routes only the 17 internally driven multi-terminal signal nets, with named gates preserved.
- Adapts metal3 trunk positions and metal2 branch offsets across attempts.
- Conservative static same-layer metal clearance test, then Magic DRC per trial.
- Parses hierarchical `.subckt` pin order for extraction-based opens, cross-net shorts, power shorts.
- Writes checkpoint after each accepted net; supports safe resume and search-budget increases.
- Does not route primary I/O, VDD/GND, nor imply full-layout LVS.
