#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"
STATE_DIR="$HATCH_HOOK_STATE_DIR/gameright-size-sweep"
mkdir -p "$STATE_DIR"
STATE="$STATE_DIR/state.json"
STREAK_FILE="$STATE_DIR/inconclusive-streak"
ERR_FILE="$STATE_DIR/last-trigger-stderr.txt"
OUT="$(python3 "$HOME/workspace/tools/size-sweep-trigger.py" --state "$STATE" --scratch "$STATE_DIR/scratch" 2>"$ERR_FILE" || true)"
if [ -z "$OUT" ]; then
  STREAK=0
  if [ -f "$STREAK_FILE" ]; then STREAK="$(cat "$STREAK_FILE")"; fi
  STREAK=$((STREAK + 1))
  if [ "${HATCH_HOOK_DRY_RUN:-0}" != "1" ]; then printf '%s' "$STREAK" > "$STREAK_FILE"; fi
  ERR_TAIL="$(tail -c 800 "$ERR_FILE" 2>/dev/null || true)"
  log "size-sweep trigger read produced no output — inconclusive (streak $STREAK). Cure: read the trigger's stderr below; the trigger must print its JSON verdict or a named problem — a traceback means the read died before its verdict, most often a stale path inside size-sweep-trigger.py. Stderr: $ERR_TAIL" '{}'
  if [ "$STREAK" -ge 3 ]; then
    wake "size-sweep trigger inconclusive $STREAK cycles running — the sweep instrument itself is down; cure it from the logged stderr, then run the sweep the trigger charters" "{\"inconclusive_streak\": $STREAK}"
  else
    silent "inconclusive read (streak $STREAK)" '{}'
  fi
  exit 0
fi
if [ "${HATCH_HOOK_DRY_RUN:-0}" != "1" ]; then printf '0' > "$STREAK_FILE"; fi
DECISION="$(printf '%s' "$OUT" | jq -r '.decision // "silent"')"
REASON="$(printf '%s' "$OUT" | jq -r '.reason // "no reason"')"
log "size-sweep trigger check" "$OUT"
if [ "$DECISION" = "wake" ]; then
  wake "$REASON" "$OUT"
else
  silent "$REASON" "$OUT"
fi
