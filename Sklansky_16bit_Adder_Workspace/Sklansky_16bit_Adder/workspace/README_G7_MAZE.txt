Sklansky16 G7_0 cross-block signal-fanout A* patch
===================================================
Source reviewed: 16-bit router archive G7_0_16bit_debug.tar.gz.

Mechanism:
* The verified lower 8-bit layout already contains an M3 G7_0 conductor
  and a top-level label at (2570.0, 1192.0) um, but it is not an external
  output port of the complete 16-bit design.
* The patched router detects existing lower-driver M3 labels GENERICALLY;
  it no longer requires a straight Metal2/4/5 trunk from the crowded
  lower gate output when extending the net into a new higher-level block.
* It uses bounded A* in M3/M4/M5 to connect each new sink from its own
  terminal to the existing lower M3 port, with Via3/Via4 clearance tests.
* Existing physical wire and future terminal collision screening remain.
* Every proposed route must PASS FULL Magic DRC and extracted connectivity
  audit. This patch does NOT disable any auditing or promise LVS success.

Offline validation on the saved 66-net layout:
* 9 sink branches generated.
* 0 collisions between new Metal4 shapes and saved Metal4 shapes.
* 0 collisions between new Metal2 pads and saved Metal2 shapes.
* Existing M3 G7_0 source port contact is intentionally reused.
* No blocked future terminals by the existing reserved-terminal guard.
* 4 regression tests passed (one uses the uploaded checkpoint).

Installation from EXISTING 16-bit workspace, with ZIP copied there:
  unzip -o Sklansky16_G7_0_Crossblock_Maze_Patch.zip
  python3 apply_g7_maze_patch.py
  python3 -m compileall -q magic/pnr16/router
  PYTHONPATH=magic/pnr16/router python3 -m unittest \
    -v magic.pnr16.router.test_signal_maze

Safe checkpoint copy and router run:
  SRC=magic/verification/runs/sixteen_20261202_064520
  DST=magic/verification/runs/sixteen_20261202_064520_g7maze
  test -d "$SRC" && test ! -e "$DST" && cp -a "$SRC" "$DST"
  set -o pipefail
  python3 magic/pnr16/router/route_16bit.py --run "$DST" \
    --power-maze --max-signal-attempts 70 --max-io-attempts 90 \
    --max-power-attempts 50 2>&1 | tee sklansky16_g7maze.log

Actual Magic + final Netgen LVS are still required in your Docker environment.
