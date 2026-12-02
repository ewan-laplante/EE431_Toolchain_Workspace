#!/bin/sh
set -eu
HERE=$(pwd)
if [ ! -f "$HERE/sch/Sklansky_16bit_custom_SKY130.sch" ] || [ ! -f "$HERE/magic/pnr16/pipeline_16bit.py" ]; then
    echo "ERROR: Run this from the existing 16-bit adder workspace directory." >&2
    exit 2
fi
EIGHT=/home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_8bit_Adder/workspace
if [ ! -d "$EIGHT" ]; then
    echo "ERROR: Source 8-bit workspace not found: $EIGHT" >&2
    exit 2
fi
printf '%s\n' '=== Python syntax ==='
python3 -m compileall -q magic/pnr16
printf '%s\n' '=== Static source checks ==='
python3 -m unittest discover -s magic/pnr16 -p 'test_static_16bit.py' -v
printf '%s\n' '=== Import exact DRC/LVS-verified 8-bit layout ==='
python3 magic/pnr16/import_verified_8bit.py --eight-workspace "$EIGHT"
printf '%s\n' '=== 16-bit preflight ==='
python3 magic/pnr16/pipeline_16bit.py --preflight
printf '%s\n' '=== Setup complete. No 16-bit physical route has been run. ==='
