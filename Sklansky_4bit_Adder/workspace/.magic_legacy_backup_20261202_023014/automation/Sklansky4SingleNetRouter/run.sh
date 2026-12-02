#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NET="${1:-G0}"
MODE="${2:---prepare}"
case "$MODE" in
  --prepare) exec python3 "$HERE/route_one.py" --net "$NET" ;;
  --execute) exec python3 "$HERE/route_one.py" --net "$NET" --execute ;;
  *) echo "Usage: bash run.sh [signal-net] [--prepare|--execute]" >&2; exit 2 ;;
esac
