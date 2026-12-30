#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

mkdir -p "$HATCH_HOOK_STATE_DIR"
STATE_PATH="$HATCH_HOOK_STATE_DIR/empty-state.json"

OUT="$(cd "$HOME/workspace/DepthDriver" && timeout 240 python3 tools/gpu_board_list.py --live --client "$HOME/workspace/tools/laptop-queue.py" --post-empty "$STATE_PATH" 2>/tmp/gpu-board-list-derivation.err || true)"

if [ -z "$OUT" ]; then
  log "derivation failed" "$(python3 -c 'import json,sys; print(json.dumps({"err": open("/tmp/gpu-board-list-derivation.err").read()[-400:]}))' 2>/dev/null || echo '{}')"
  silent "derivation failed; the feeder names the stale list itself and the next poll retries" '{}'
fi

SUMMARY="$(printf '%s' "$OUT" | python3 -c 'import json,sys
try:
    rec = json.load(sys.stdin)
    cards = rec.get("cards", [])
    ready = sum(1 for c in cards if c.get("standing") == "ready")
    print(json.dumps({"cards": len(cards), "ready": ready}))
except Exception:
    print("{}")')"
log "board list derived" "$SUMMARY"
silent "board list derived and stored" "$SUMMARY"
