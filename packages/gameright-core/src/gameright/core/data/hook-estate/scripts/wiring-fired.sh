#!/usr/bin/env bash
# wiring-fired (GR #1409): carry wiring.fired journal events to
# main's chat — the house's standing event-to-chat wake form,
# pointed at the wiring consumer's firings.
#
# The read is the endpoint's own tail, not the public feed:
# the feed carries the whole served window (tens of MB at
# journal scale), while /tail?from=<cursor> is bounded by the
# cursor's own gap. The tail requires a publish token; the
# script reads the orchestrator's token file from the
# deployment and never prints it. The cursor stands in
# ~/hooks/state/wiring-fired-cursor.json; a first stand seeds
# it at the journal's head — history is not re-delivered.
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

DEPLOY="$HOME/workspace/coordination/signal-deployment"
STATE="$HOME/hooks/state/wiring-fired-cursor.json"
TOKEN="$(cat "$DEPLOY/orchestrator.token")"
ENDPOINT="http://127.0.0.1:18790"

latest="$(curl --fail --silent --show-error --max-time 20 -H "Authorization: Bearer $TOKEN" "$ENDPOINT/tail?from=999999999" 2>/dev/null | jq -r '.latest // 0')" || { log "tail head read failed" '{}'; silent "journal tail unreachable this poll" '{}'; }
if [ ! -f "$STATE" ]; then
  printf '{"last_seq": %s}\n' "${latest:-0}" > "$STATE"
  silent "wiring hook seeded at the journal head (seq ${latest:-0})" '{}'
fi
cursor="$(jq -r '.last_seq // 0' "$STATE")"
body="$(curl --fail --silent --show-error --max-time 30 -H "Authorization: Bearer $TOKEN" "$ENDPOINT/tail?from=$((cursor + 1))" 2>/dev/null)" || { log "tail read failed" '{}'; silent "journal tail unreachable this poll" '{}'; }
newest="$(printf '%s' "$body" | jq -r '.latest // 0' 2>/dev/null)" || { log "tail parse failed" '{}'; silent "journal tail unparseable this poll" '{}'; }
firings="$(printf '%s' "$body" | jq -c '[.events[]? | select(.event.type == "wiring.fired") | {seq: .seq, summary: .event.summary, refs: .event.refs}]' 2>/dev/null)" || { log "tail parse failed" '{}'; silent "journal tail unparseable this poll" '{}'; }
printf '{"last_seq": %s}\n' "${newest:-$cursor}" > "$STATE"
count="$(printf '%s' "$firings" | jq 'length')"
if [ "${count:-0}" -gt 0 ]; then
  log "wiring firings sighted" "{\"count\": $count}"
  wake "wiring: $count main-carried due condition(s) fired" "{\"firings\": $firings}"
fi
silent "no wiring firings this poll" '{}'
