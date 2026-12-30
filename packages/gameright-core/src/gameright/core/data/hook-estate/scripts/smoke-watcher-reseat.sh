#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

OUT="$(timeout 240 "$HOME/.venvs/gameright/bin/python" "$HOME/workspace/DepthDriver/tools/smoke_signals.py" reseat 2>/dev/null || true)"
PARSED="$(printf '%s' "$OUT" | python3 -c '
import json, sys
try:
    d = json.load(sys.stdin)
    print(d.get("decision", ""))
    print(d.get("reason", ""))
except Exception:
    print("")
    print("")
' || true)"
DECISION="$(printf '%s\n' "$PARSED" | sed -n '1p')"
REASON="$(printf '%s\n' "$PARSED" | sed -n '2p')"

if [ -z "$DECISION" ]; then
  log "reseat watch read inconclusive" '{}'
  silent "reseat watch read inconclusive; no state change" '{}'
fi

if [ "$DECISION" = "wake" ]; then
  wake "$REASON" "$OUT"
  exit 0
fi

log "reseat watch silent" '{}'
silent "$REASON" "$OUT"
