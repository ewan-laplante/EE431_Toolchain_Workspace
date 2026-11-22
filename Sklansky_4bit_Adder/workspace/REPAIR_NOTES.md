# Repairs after first ngspice log

## What was fixed

- **`Sklansky_4bit_tb.sch`:** Removed the unwanted vertical connections between each pulse-source ground node and the next input's positive node (`A1`, `A2`, `A3`, `B1`, `B2`, `B3`). This caused the prior `Net shorted: 0 - A1` and `instance vb3 is a shorted VSRC` errors.
- **`XOR.sch`:** Removed transistor `M6`, which occupied *exactly* the same position as `M1`. This corrects the duplicate-instance error, but it **does modify the working XOR device implementation**. Your original untouched `XOR.sch`, including `M6`, remains in `original_uploads/XOR.sch` for reference. Review before treating simulated timing/power as authoritative.
- **`setup_sky130_symbols.py`:** Checks that all four SKY130 transistor symbols actually exist and safely appends their parent library to project-local `xschemrc`; retains any existing project-local settings.
- **`run_exhaustive.sh`:** Runs symbol setup before netlisting and stops early on errors, instead of interpreting stale waveform files as a passing test.
- **`verify_testbench_structure.py`:** Added static regression checks for the pulser separation and XOR overlap.

## Install (extract in your existing `workspace` directory)

**Back up current working files first** if you have edited them after extraction. The ZIP contains the complete project and overwrites the identically named `.sch`, `.sym`, `.py`, and `.sh` files. It intentionally does **not** contain or overwrite your local `devices/` symbol folder.

```bash
unzip -o Sklansky_4bit_TB_REPAIRED.zip
bash run_exhaustive.sh
```

Your ngspice SKY130 model library was detected correctly in the earlier run, but the **Xschem transistor symbols** still need to exist at e.g.
`/usr/local/share/pdk/sky130A/libs.tech/xschem/sky130_fd_pr/nfet3_01v8.sym`. If the setup script cannot find them, run its suggested `find` command and add their parent directory to your Xschem library path.

## Validation status

These files passed static connection/file checks. Xschem, ngspice, and SKY130 are not installed in the packaging environment, so **transistor-level correctness is not yet verified**. After the symbol and short-circuit fixes, warnings about unconnected internal nodes may still require reviewing the user-designed transistor schematics. Do not treat a static PASS as electrical verification.
