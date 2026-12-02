# Sklansky4 I/O Router — Experimental signal-port stage

This terminal-only tool continues from a **completed 17/17 internally routed**
`Sklansky4IncrementalRouter` run. It attempts to add 13 *conductive* top-level
Magic ports while preserving all original 22 gate instances and six `.mag` cell
masters. The inputs are A0/B0 through A3/B3; the outputs are S0, S1, S2,
S3, and Cout (the G3_0/Y carry).

**Verification per accepted candidate:** fresh Magic `drc(full)` after saving
and reloading, `port check`, real Metal3 port label plus `port` declaration
in the saved `.mag`, `ext2spice lvs` top-level subcircuit port presence, gate
to-port electrical connectivity, preservation of all 17 internally connected
signal nets, and no joining of different logical gate-pin signals. It records
failed candidates and keeps the last good checkpoint. The attempts use
fixed multilayer route patterns with alternative tracks; this is **not**
a general obstacle-aware router or guaranteed to route every net.

## Installation

Copy `Sklansky4IORouter.zip` to the Ubuntu host's shared `magic/automation`
folder. Inside EE431 Docker:

```sh
cd /home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation
unzip -n Sklansky4IORouter.zip
cd Sklansky4IORouter
```

Use your **existing successful** internal routing run, whose `progress.json`
contains `"status": "ALL_17_INTERNAL_SIGNAL_NETS_VERIFIED"`:

```sh
SEED=/home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace/magic/automation/Sklansky4IncrementalRouter/runs/batch_20261202_013535
ls -lh "$SEED/Sklansky_4bit_Routed.mag" "$SEED/progress.json"
```

To preview the 13-port plan *without* invoking Magic:

```sh
bash run.sh --seed-run "$SEED" --prepare
```

**Recommended first physical test: only A0 and B0:**

```sh
bash run.sh --seed-run "$SEED" --execute --max-ports 2 --max-candidates 24
```

A successful output prints `PASS: physical port, fresh DRC=0, extracted
connectivity` for each new port. A failing port reports `NOT ROUTED` and
leaves the last verified layout unmodified. The result directory is
`runs/io_<timestamp>/` and contains `io_progress.json`, the current
`Sklansky_4bit_IO_Routed.mag`, `checkpoints/` and the `trials/` logs.

To continue from that exact run:

```sh
RUN=$(find runs -maxdepth 1 -type d -name 'io_*' | sort | tail -n 1)
python3 -m json.tool "$RUN/io_progress.json" | head -n 75
bash run.sh --seed-run "$SEED" --execute --resume "$RUN" --max-ports 11 --max-candidates 48
```

If something fails, inspect the last attempts:

```sh
python3 -m json.tool "$RUN/io_progress.json" | head -n 150
ls -t "$RUN/trials" | head -n 25
```

You can always open the last accepted layout, even after a failed candidate:

```sh
cd "$RUN"
magic -rcfile /usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc Sklansky_4bit_IO_Routed
```

Press `v` in Magic to fit the layout onscreen.

## Outputs and limitations

`Sklansky_4bit_IO_Routed.mag` is **not** equivalent to a fabrication-ready
adder, even if all 13 signal ports are accepted. This stage does **not**
connect VDD or GND, and the XOR master has `space` power labels rather than
extractable supply ports. It does not run full LVS against Xschem. Full chip
validation must follow once the supply connectivity is properly addressed.

The seed run is copied into a new isolated folder and is never modified. The
package includes a snapshot of the original six master cells and placement;
its SHA256 digests must match those in your source internal-routing run.

## Self tests

```sh
python3 -m unittest discover -s tests -v
```

Local software unit tests **do not** execute Magic. Actual route geometry,
DRC and extraction results require your EE431 Docker environment.

## Implementation notes

- Magic's `label` command is used with an explicit `metal3` layer. The port
  is declared with `port <name> make <index>` and metadata.
- Input fanouts use Metal2 escapes, Via2 and a Metal3 trunk to a left-hand pad.
- Outputs use the gate's actual Y contact, Metal2 escape and Metal3 trunk
  reaching a pad above the placed core.
- Rejecting a candidate never writes to the committed top-level cell.
- A zero-DCR count by itself is insufficient for acceptance; extraction,
  port identity and no-cross-net-short checks must also pass.
