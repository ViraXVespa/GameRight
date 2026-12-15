#!/usr/bin/env bash
# Friction append hook: fires the GameRight friction scrape per
# entry (GameRight issue #639). The detector half of the append
# trigger — a thin shell over `gameright status friction-scrape`,
# so the decision it makes is the decision the command's tests
# cover. On each poll it reads the pool against the consumed set
# and the hook's fired set: entries pending and not yet fired on
# wake the desk with their headings, and the scrape the wake
# carries runs for exactly those entries. The fired set is
# recorded on real runs only — a dry run consumes no detection.
# The 4-hourly scrape cadence remains as backstop: it reads the
# same pending computation, and an entry either path consumed is
# invisible to the other.
#
# Installation (the desk's act, on the build's landing): copy
# this script to ~/hooks/scripts/gameright-friction-append.sh and
# register a hook definition beside the house's others — prompt:
# the friction scrape's standing brief, scoped to the entries the
# wake payload names; delivery: the GameRight desk chat; a
# five-minute poll is the house's standing gate cadence.
#
# Configuration, by environment: GAMERIGHT_BIN (the gameright
# executable; default: gameright on PATH), GAMERIGHT_FRICTION_POOL
# and GAMERIGHT_FRICTION_STATE (the house files; defaults below).
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

GR="${GAMERIGHT_BIN:-gameright}"
POOL="${GAMERIGHT_FRICTION_POOL:-$HOME/workspace/coordination/gameright-friction-pool.md}"
STATE="${GAMERIGHT_FRICTION_STATE:-$HOME/workspace/gameright-chat/friction-scrape-state.md}"
FIRED="$HOME/hooks/state/gameright-friction-append/fired.json"
DRY="${HATCH_HOOK_DRY_RUN:-0}"

mkdir -p "$(dirname "$FIRED")"

args=(status friction-scrape --pool "$POOL" --state "$STATE" --fired "$FIRED")
if [[ "$DRY" != "1" ]]; then
  args+=(--record-fired)
fi

out="$("$GR" "${args[@]}" 2>/dev/null || true)"

fire_lines="$(printf '%s\n' "$out" | grep '^Friction fire: ' || true)"
result_line="$(printf '%s\n' "$out" | grep '^RESULT ' || true)"

log "friction-append-check" "{\"result\":\"$result_line\"}"

if [[ -z "$fire_lines" ]]; then
  silent "Friction append hook: no entry to fire on ($result_line)"
fi

payload="$(printf '%s\n' "$fire_lines" | python3 -c '
import json, sys
entries = [line[len("Friction fire: "):] for line in sys.stdin.read().splitlines() if line]
print(json.dumps({"entries": entries}))
')"
count="$(printf '%s\n' "$fire_lines" | wc -l)"

wake "Friction pool: $count entr$( [[ "$count" == 1 ]] && echo y || echo ies ) appended and not yet scraped" "$payload"
