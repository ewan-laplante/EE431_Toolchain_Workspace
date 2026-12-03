#!/usr/bin/env bash
set -euo pipefail
workspace=$(cd "$(dirname "$0")/.." && pwd)
app=${LOGICFORGE_APP_DIR:-$workspace}
while [[ ! -f "$app/logicforge/physical_flow.py" && "$app" != / ]]; do
    app=$(dirname "$app")
done
if [[ ! -f "$app/logicforge/physical_flow.py" ]]; then
    printf '%s
' 'Set LOGICFORGE_APP_DIR to the LogicForgeStudio application directory.' >&2
    exit 2
fi
export PYTHONPATH="$app${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m logicforge.physical_flow "$workspace" "$@"
