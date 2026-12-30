#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"
OUT="$(python3 "$HOME/workspace/tools/gpu-smoke-signal.py" 2>/dev/null || true)"
if [ -z "$OUT" ]; then
  log "queue read produced no output — inconclusive" '{}'
  silent "inconclusive read" '{}'
  exit 0
fi
DECISION="$(printf '%s' "$OUT" | jq -r '.decision // "silent"')"
REASON="$(printf '%s' "$OUT" | jq -r '.reason // "no reason"')"
log "gpu tenancy check" "$OUT"
if [ "$DECISION" = "wake" ]; then
  wake "$REASON" "$OUT"
else
  silent "$REASON" "$OUT"
fi