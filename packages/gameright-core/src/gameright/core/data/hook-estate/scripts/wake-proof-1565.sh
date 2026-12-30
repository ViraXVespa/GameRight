#!/usr/bin/env bash
# wake-deliver (GR #1565 wake-proof specimen): the generic
# event-to-chat wake form of the re-derived chain.
#
# The chain side is one question to the store: which delivery
# rows stand for my desk, not yet delivered? Delivery state is
# a column in the store (deliveries.delivered_at) — there is no
# cursor file, no tail of the event stream, no per-desk logic:
# DESK and STORE are the only parameters, and in the landed
# form this one script is generated per desk from the store's
# desk registry (desk name + chat id as data).
#
# The carrying is the platform's: this script's wake decision
# is delivered by the platform into the chat the hook's
# delivery field addresses ({surface: side_chat, to: <chat id>}).
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

STORE="/tmp/wake-proof-1565/deliveries.db"
DESK="GameRight"

rows="$(python3 - "$STORE" "$DESK" <<'PY'
import json, sqlite3, sys
db = sqlite3.connect(sys.argv[1])
out = [
    {"id": r[0], "kind": r[1], "summary": r[2], "refs": json.loads(r[3])}
    for r in db.execute(
        "SELECT id, kind, summary, refs FROM deliveries"
        " WHERE desk = ? AND delivered_at IS NULL ORDER BY id",
        (sys.argv[2],),
    )
]
print(json.dumps(out))
PY
)" || { log "delivery store read failed" '{}'; silent "delivery store unreachable this poll" '{}'; }

count="$(printf '%s' "$rows" | jq 'length')"
if [ "${count:-0}" -gt 0 ]; then
  log "deliveries standing ($DESK)" "{\"count\": $count}"
  wake "signal delivery: $count deliverie(s) for the $DESK desk" "{\"deliveries\": $rows}"
fi
silent "no deliveries for $DESK" '{}'
