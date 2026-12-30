#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

STATE_FILE="$HATCH_HOOK_STATE_DIR/state.txt"
mkdir -p "$HATCH_HOOK_STATE_DIR"
[ -f "$STATE_FILE" ] || printf 'empty_streak=0\nwoken=0\n' > "$STATE_FILE"
# shellcheck disable=SC1090
source "$STATE_FILE"

OUT="$(timeout 120 python3 "$HOME/workspace/tools/laptop-queue.py" status 2>/dev/null || true)"
PENDING="$(printf '%s\n' "$OUT" | grep -E '^pending: [0-9]+' | grep -oE '[0-9]+' | head -1 || true)"
RUNNING="$(printf '%s\n' "$OUT" | grep -E '^running: [0-9]+' | grep -oE '[0-9]+' | head -1 || true)"

if [ -z "${PENDING:-}" ] || [ -z "${RUNNING:-}" ]; then
  log "queue read inconclusive" '{"pending":"","running":""}'
  silent "queue read inconclusive; no state change" '{}'
fi

if [ "$PENDING" -gt 0 ] || [ "$RUNNING" -gt 0 ]; then
  if [ "${HATCH_HOOK_DRY_RUN:-0}" != "1" ]; then
    printf 'empty_streak=0\nwoken=0\n' > "$STATE_FILE"
  fi
  log "gpu lane occupied" "{\"pending\":$PENDING,\"running\":$RUNNING}"
  silent "gpu lane occupied" "{\"pending\":$PENDING,\"running\":$RUNNING}"
fi

# Lane empty on this read.
empty_streak=$((empty_streak + 1))
if [ "${HATCH_HOOK_DRY_RUN:-0}" != "1" ]; then
  printf 'empty_streak=%s\nwoken=%s\n' "$empty_streak" "$woken" > "$STATE_FILE"
fi
log "gpu lane empty read" "{\"streak\":$empty_streak,\"woken\":$woken}"

if [ "$empty_streak" -ge 2 ] && [ "$woken" = "0" ]; then
  if [ "${HATCH_HOOK_DRY_RUN:-0}" != "1" ]; then
    printf 'empty_streak=%s\nwoken=1\n' "$empty_streak" > "$STATE_FILE"
  fi
  wake "gpu lane empty across two consecutive reads" "{\"pending\":0,\"running\":0,\"streak\":$empty_streak}"
fi

silent "gpu lane empty, streak below threshold or already woken" "{\"streak\":$empty_streak,\"woken\":$woken}"
