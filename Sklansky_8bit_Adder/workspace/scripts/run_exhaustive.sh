#!/usr/bin/env bash
# Compatibility with 4-bit workflow: quick by default; explicit --full for 65536 vectors
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
case "${1:---quick}" in
  --quick) exec bash "$ROOT/scripts/run_simulation.sh" quick;;
  --extension) exec bash "$ROOT/scripts/run_simulation.sh" extension;;
  --full) exec bash "$ROOT/scripts/run_simulation.sh" full;;
  *) echo 'Usage: bash scripts/run_exhaustive.sh [--quick|--extension|--full]' >&2;exit 2;;
esac
