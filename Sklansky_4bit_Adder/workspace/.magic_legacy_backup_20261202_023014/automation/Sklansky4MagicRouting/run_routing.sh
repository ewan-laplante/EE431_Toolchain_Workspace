#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$(cd "$HERE/../../.." && pwd)"
PARENT="$WS/magic/automation/placement_runs"
if [[ ! -d "$PARENT" ]]; then
  echo "ERROR: No placement_runs directory at $PARENT" >&2
  exit 1
fi
if [[ -z "${PLACEMENT:-}" ]]; then
  mapfile -t DIRS < <(find "$PARENT" -mindepth 1 -maxdepth 1 -type d -name 'placed_*' | sort -r)
  if [[ "${#DIRS[@]}" -eq 0 ]]; then echo 'ERROR: No placed_* runs found' >&2; exit 1; fi
  PLACEMENT="${DIRS[0]}"
fi
exec python3 "$HERE/route_4bit.py" --placement "$PLACEMENT" "$@"
