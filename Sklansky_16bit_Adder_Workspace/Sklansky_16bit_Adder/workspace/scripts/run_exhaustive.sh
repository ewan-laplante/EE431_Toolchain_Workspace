#!/usr/bin/env bash
set -euo pipefail
echo "Full 16-bit exhaustive testing requires 2^32 vectors and is impractical for ngspice."
echo "Use: bash scripts/run_simulation.sh extension-full  # 131072 extension input combinations"
exit 1
