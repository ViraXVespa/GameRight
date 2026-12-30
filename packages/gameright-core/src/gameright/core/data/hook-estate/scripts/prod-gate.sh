#!/usr/bin/env bash
# Prod gate: the mechanical pre-reads of the five-minute prod (Vira's
# standing question to main), decided by script so an agent wakes only
# when something changed or the hourly backstop falls due.
# Signals (any one wakes): the gates registry changed; the driver
# checkpoint is older than 3 hours; the laptop-queue status snapshot
# changed; every 12th poll (~1h) wakes regardless, for the full agentic
# read the script cannot see (desk arrivals live in chats, not files).
# The question itself, and acting on its answer, stay with the woken
# agent. State lives under ~/hooks/state/prod-gate/.
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

STATE_DIR="$HOME/hooks/state/prod-gate"
STATE_FILE="$STATE_DIR/state.json"
GATES="$HOME/workspace/coordination/gates.md"
CHECKPOINT="$HOME/workspace/goals/depthdriver-remaining-non-hardware-prs/hidden_files/driver-checkpoint.md"
QUEUE="$HOME/workspace/laptop-queue.py"
DRY="${HATCH_HOOK_DRY_RUN:-0}"

mkdir -p "$STATE_DIR"

queue_out=""
if [[ -x "$QUEUE" ]]; then
  queue_out="$(timeout 20 python3 "$QUEUE" status 2>/dev/null || true)"
fi

verdict="$(python3 - "$STATE_FILE" "$GATES" "$CHECKPOINT" "$DRY" <<'PY' "$queue_out"
import hashlib, json, os, sys, time

state_file, gates_path, checkpoint_path, dry = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
queue_out = sys.argv[5] if len(sys.argv) > 5 else ""

def h(text):
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:16]

try:
    with open(state_file) as f:
        state = json.load(f)
except Exception:
    state = {}

try:
    with open(gates_path, errors="replace") as f:
        gates_hash = h(f.read())
except Exception:
    gates_hash = ""

try:
    checkpoint_age_h = (time.time() - os.path.getmtime(checkpoint_path)) / 3600.0
except Exception:
    checkpoint_age_h = -1.0

queue_hash = h(queue_out) if queue_out else ""

signals = []
if not state:
    signals.append("first-run: baseline unset, full read owed")
else:
    if gates_hash and state.get("gates_hash") and gates_hash != state["gates_hash"]:
        signals.append("gates registry changed")
    if checkpoint_age_h > 3:
        signals.append("driver checkpoint stale: %.1fh old" % checkpoint_age_h)
    if queue_hash and state.get("queue_hash") and queue_hash != state["queue_hash"]:
        signals.append("laptop-queue status changed")

poll_count = int(state.get("poll_count", 0)) + 1
if state and poll_count % 12 == 0:
    signals.append("hourly backstop: full agentic read due")

new_state = {
    "gates_hash": gates_hash or state.get("gates_hash", ""),
    "queue_hash": queue_hash or state.get("queue_hash", ""),
    "poll_count": poll_count,
    "last_poll_ts": int(time.time()),
}
if dry != "1":
    try:
        with open(state_file, "w") as f:
            json.dump(new_state, f)
    except Exception:
        pass

print(json.dumps({"signals": signals, "poll_count": poll_count,
                  "checkpoint_age_h": round(checkpoint_age_h, 2)}))
PY
)"

log "prod-gate-check" "$verdict"

signals="$(printf '%s' "$verdict" | python3 -c 'import json,sys; print("; ".join(json.load(sys.stdin)["signals"]))')"

if [[ -n "$signals" ]]; then
  wake "Prod gate: $signals" "$verdict"
else
  silent "Prod gate: no mechanical signal (gates unchanged, checkpoint fresh, queue snapshot unchanged)"
fi
