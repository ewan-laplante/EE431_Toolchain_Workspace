# Release notes — LogicForge Studio

## New in this update — run only the steps you need

- **Verify-only:** Check an existing workspace's current symbol paths, saved waveforms, or a hand-written expected CSV without rebuilding a circuit.
- **Recheck edited logic:** Rerun the BDD ideal-Boolean check against the current generated `.sch` wiring instead of trusting a saved proof. This only supports mapped LogicForge gate instances, not arbitrary transistor schematics.
- **Build in stages:** Skip independent reference checking, testbench creation, formal checking, or packaging. Add a testbench to a previously made `.sch/.sym` without replacing the circuit.
- **Independent simulation stages:** Netlist with Xschem, simulate an existing `.spice` with ngspice, or verify an existing waveform, all via separate runner modes. The GUI can launch each step explicitly with live log polling and a stop control.
- **Technology/buffering comparisons:** Batch multiple saved variants, with per-variant status, pre-layout delay/load estimates, repeater count and CSV/JSON reports. Missing characterization stays unreported.
- **One-step packaging:** Archive an existing hand-edited workspace without rerunning anything.
- **Updated Help/README:** Human-readable steps and project-specific skipped-stage notes, plus `WORKFLOWS.md` and example comparisons.

## Added (previous release)

- **Hierarchical CircuitVerse projects.** Parent and child `SubCircuit` scopes are exported as separate Xschem schematics and reusable symbols; the parser also builds a flattened circuit for Boolean verification.
- **Exact ideal-Boolean equivalence.** A reduced ordered BDD compares the CircuitVerse gate graph with gates, labeled wires and child instances read back from the written Xschem files. It reports PASS, FAIL or INCONCLUSIVE; it does not prove transistor models.
- **Liberty and LEF imports.** Liberty pin loads, max-capacitance/transition metadata and sampled delay tables feed estimated load/path reports. LEF provides macro dimensions and pin metadata.
- **Experimental timing-guided buffer insertion.** Uses Liberty delay tables, estimated net load, and driver max-capacitance. A configurable minimum gain avoids adding buffers solely to satisfy a fanout preference when that would worsen estimated delay. Custom or standard Buffer mappings work if their characterization is provided. Fanout mode remains available without Liberty.
- **Analysis tab updates.** Structural stage and fanout charts, plus post-build estimated critical path, net loading bars and repeater counts.
- **Updated layout and instructions.** A more restrained application UI, clearer Help content, and generated workspace READMEs with commands in the right order.

## Still in development

- Sequential logic conversion and clock-aware verification.
- Magic VLSI automated layout, DRC/LVS and extracted netlist integration.

## Verification boundary

Unit/logic tests and API smoke tests are performed locally. We cannot guarantee PDK compatibility or transistor-level electrical correctness without running Xschem/ngspice and Magic with the actual selected process libraries. Timing estimates do not replace routed STA.

### Model configuration patch
The generated configure_models.py now handles model markers embedded in Xschem value properties and can be rerun safely.

## Workspace reliability update

- Fixed repeated/model marker configuration on real generated testbench properties.
- Made model configuration all-or-nothing across quick/full benches.
- Made overwrite/rebuild transactional, preventing interrupted or failed builds from modifying an old workspace.
- Switched generated waveform verification to a streaming parser and added analog/time validation.
- Fixed skipped-reference-check execution and build-without-ZIP GUI response.
- Added targeted regression tests and tested the local API build flow.

Limit: Actual Xschem and ngspice were not available in the test environment.


### Local Xschem pin/label symbols
- New workspaces ship input, output, bidirectional, and net-label symbols next to the schematics, so their rendering doesn't depend on a project-wide `xschemrc` being loaded.
- Legacy `devices/` references still work with bundled compatibility copies.
- Added `repair_pins.py` to repair a previously generated workspace without overwriting the user’s gate designs.
- Workspace structural checks now catch missing built-in symbols instead of silently treating the built-ins as always available.
