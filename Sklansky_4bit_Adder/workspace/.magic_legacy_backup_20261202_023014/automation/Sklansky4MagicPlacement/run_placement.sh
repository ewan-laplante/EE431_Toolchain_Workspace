#!/usr/bin/env bash
# Run inside the EE431 Docker container, after placing this folder anywhere.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_WORKSPACE=/home/ee431/workspace/EE431_Toolchain_Workspace/Sklansky_4bit_Adder/workspace
WORKSPACE="${SKLANSKY_WORKSPACE:-$DEFAULT_WORKSPACE}"
python3 "$HERE/place_4bit.py" --workspace "$WORKSPACE" "$@"
