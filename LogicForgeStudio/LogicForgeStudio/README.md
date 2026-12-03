# LogicForge Studio

LogicForge Studio is a local Python application for CircuitVerse and Xschem circuit workflows. The browser interface can create transistor-level simulation projects and gate-level Magic placement and routing workspaces. The physical flow currently supports SKY130A, uploaded custom Magic masters, and imported Magic layouts for independent verification.

## Requirements

The schematic-generation workflow requires Python 3.10 or newer. The physical EDA workflow additionally uses Xschem, Magic, Netgen, ngspice, and SKY130A open_pdks. These tools are provided in the EE431 toolchain environment.

Set PDK_ROOT to the directory containing the sky130A installation when it is not /usr/local/share/pdk. LogicForge creates temporary Xschem settings, tool logs, generated workspaces, profiles, and simulation files under the project directory. Custom uploads are copied into each generated workspace.

## Start the application

From the LogicForgeStudio directory, run:

    python3 launch.py serve --port 8765

Open http://127.0.0.1:8765. The server binds to loopback. To run without opening a browser, append --no-browser. The existing ./run.sh launcher runs the same application.

The existing conversion command remains available:

    python3 launch.py inspect --cv examples/cv/4_bit_Sklansky_Tree_Adder__11_22_2026__11_22_02_AM.cv
    python3 launch.py build --cv /path/to/design.cv --out outputs/workspaces

The older generator supports its own configured processes and reference checks. Its artifacts are kept under outputs/workspaces when using the in-application default. The physical-design flow is selected in the browser and writes under outputs/eda.

## Create a physical workspace

Choose **Xschem Schematic** to upload a primary .sch file and its required symbols, subcircuit schematics, and supporting files. Dependency ZIP files may contain subdirectories. Preserve filenames and relative paths. Xschem produces a SPICE netlist in the generated workspace, and LogicForge resolves hierarchy and pin order from the generated subcircuit declarations. Xschem messages about intentionally unused schematic nets are retained in netlists/xschem.log.

Choose **CircuitVerse CSV** to use the existing gate-connection format. A CircuitVerse .cv file can also be selected in the existing conversion workflow. The physical browser route accepts the normalized gate CSV so both input paths share the same connectivity graph and physical backend.

For **Physical Cell Source**, select an installed standard library or upload custom .mag cells individually or in a ZIP. The server discovers installed SKY130A standard-cell libraries. The fresh-routing engine is validated with SKY130A HD and compatible uploaded custom cells. Each graph pin must map to a Magic port with a compatible signal or supply role. Set a mapping when the subcircuit name, physical cell name, or formal pin name is ambiguous. The preview shows every resolved pin mapping before workspace creation.

The imported-layout workflow verifies a supplied top-level .mag and its uploaded child cells. It runs Magic full-chip DRC, extracts physical connectivity, audits external ports, power and ground, and compares the extracted circuit with the uploaded schematic reference in Netgen.

## Run and verify a generated workspace

Use the browser **Run workflow** action for placement, routing, independent physical verification, and any configured quick simulation. Each stage reports its own result. The workspace stores its normalized graph, reference netlist, master cells, placement map, route script, checkpoints, layout, logs, extracted netlist, DRC output, connectivity report, LVS report, and simulation waveforms.

From a terminal, run the generated wrapper:

    cd outputs/eda/<generated-workspace>
    ./scripts/run_eda.sh --stage all

The wrapper accepts --stage route, --stage verify, or --stage simulate. Set LOGICFORGE_APP_DIR to the LogicForgeStudio application directory if the workspace has moved elsewhere. Set PDK_ROOT if the SKY130A installation is outside its default location. Routing resumes from a verified saved placement with --resume.

Independent verification requires zero full-chip Magic DRC violations, successful Magic extraction, matching graph-to-layout port and pin connectivity, and a unique Netgen LVS match. Workspace generation or a completed simulation alone does not indicate routing or verification success.

## Quick simulation

Upload a vector CSV with the circuit's named input and output columns. Additional metadata columns are ignored. If no expected-vector file is supplied, LogicForge generates vectors from the normalized Boolean graph and marks that oracle source in simulation/verification.json. Optional simulation/settings.json fields are period_ns, vdd, sample_fraction, temperature_c, and corner. Simulation decks and ngspice output remain inside the workspace.

## Generated files

- outputs/eda/ contains physical EDA projects created through the browser or Python API.
- outputs/workspaces/ contains projects from the existing CircuitVerse schematic generator.
- outputs/profiles/ contains saved local application profiles unless XDG_CONFIG_HOME is set.
- verification/ contains maintained regression tests and independent acceptance evidence.
- backups/LogicForgeStudio-before-eda-upgrade.tar.gz is the pre-upgrade application backup.

Each physical project contains README.md, eda.json, eda-status.json, connectivity.json, and its own sch/, netlists/, magic/, simulation/, scripts/, and logs/ directories.

## Automated checks

Run the Python suite from this directory:

    python3 -B -m unittest discover -s tests -v
    node --check web/app.js

The browser integration test can be run with Node.js and the local Chromium test package used by this development checkout:

    node tests/browser_eda.cjs

The tests cover CircuitVerse compatibility, connectivity normalization, hierarchy, pin order, cell roles, physical simulation, unsafe or malformed uploads, and regressions in the original workspace generator.

## Troubleshooting

- **Xschem reports a missing symbol or subcircuit.** Upload the referenced .sym and .sch files and preserve dependency folders in a ZIP.
- **Physical mapping is unresolved.** Check preview errors. Supply a cell mapping that names each formal schematic pin and corresponding Magic port.
- **A standard library is visible but cannot route.** The engine accepts an installed library for physical mapping when its cells expose legal terminal access that passes Magic DRC and extraction. Fresh routing is currently validated for sky130_fd_sc_hd. Custom masters are validated per cell during placement.
- **Magic reports DRC or connectivity errors.** Review stage logs under magic/ and inspect saved checkpoints. Failed candidates do not produce a passing routing status.
- **Netgen does not match.** Compare magic/verification/layout.spice, netlists/reference.spice, the connectivity report, and magic/verification/netgen.log.
- **A job stops or the browser disconnects.** Logs and stage statuses remain in the workspace. A saved placement and route plan can be retried using --stage route --resume.
