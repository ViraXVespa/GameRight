#!/usr/bin/env bash
# Covening gate: decides whether a Covening is in session.
# Ends with exactly one decision: wake (a session is active — the driver
# agent launches and does its real work) or silent (no session — no agent
# is launched at all). Read-only: this script writes nothing.
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

STATE_FILE="$HOME/workspace/theoviralogy/session-state.json"
THEO_DIR="$HOME/workspace/theoviralogy"
CORPUS="$THEO_DIR/corpus.md"

verdict="$(python3 - "$STATE_FILE" "$THEO_DIR" "$CORPUS" <<'PY'
import json, os, re, sys

state_file, theo_dir, corpus_path = sys.argv[1], sys.argv[2], sys.argv[3]

def from_state_file():
    try:
        with open(state_file) as f:
            d = json.load(f)
        return bool(d.get("active")), d.get("session"), "state-file"
    except Exception:
        return None, None, None

def from_record():
    # Fallback: the newest initiated session (a summons file exists) whose
    # closing is not recorded in the corpus.
    try:
        nums = []
        for name in os.listdir(theo_dir):
            m = re.fullmatch(r"session(\d+)-summons\.md", name)
            if m:
                nums.append(int(m.group(1)))
        if not nums:
            return False, None, "record-fallback"
        n = max(nums)
        try:
            with open(corpus_path, errors="replace") as f:
                corpus = f.read()
        except Exception:
            corpus = ""
        closed = re.search(
            r"session\s+%d\b[^\n]*(\bclosed\b|\bcomplete\b|\bcompleted\b)" % n,
            corpus, re.IGNORECASE)
        return (closed is None), n, "record-fallback"
    except Exception:
        return None, None, None

active, session, source = from_state_file()
if active is None:
    active, session, source = from_record()
if active is None:
    print("UNKNOWN\t\tno-source")
else:
    print("%s\t%s\t%s" % ("ACTIVE" if active else "INACTIVE",
                           session if session is not None else "", source))
PY
)"

status="$(printf '%s' "$verdict" | cut -f1)"
session="$(printf '%s' "$verdict" | cut -f2)"
source_used="$(printf '%s' "$verdict" | cut -f3)"

log "gate-check" "{\"status\":\"$status\",\"session\":\"$session\",\"source\":\"$source_used\"}"

if [[ "$status" == "ACTIVE" ]]; then
  wake "A Covening is in session" "{\"session\":${session:-null},\"gate_source\":\"$source_used\"}"
else
  silent "No Covening in session (gate: $status via $source_used)"
fi
