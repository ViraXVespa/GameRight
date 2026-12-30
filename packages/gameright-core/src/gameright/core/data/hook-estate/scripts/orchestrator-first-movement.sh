#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"
FEED="https://vincentv-laptop.tail34b98c.ts.net/feed"
body="$(curl --fail --silent --show-error --max-time 15 "$FEED" 2>/dev/null)" || { log "feed fetch failed" '{}'; silent "feed unreachable this poll" '{}'; }
count="$(printf '%s' "$body" | jq -r '[.events[]? | select(.ingress == "orchestrator" or .sub_contact == "Main Chat")] | length' 2>/dev/null)" || { log "jq parse failed" '{}'; silent "feed unparseable this poll" '{}'; }
if [ "${count:-0}" -gt 0 ]; then
  first="$(printf '%s' "$body" | jq -c '[.events[]? | select(.ingress == "orchestrator" or .sub_contact == "Main Chat")] | first' 2>/dev/null)"
  log "orchestrator event sighted" "{\"count\": $count}"
  disable_after_run
  wake "orchestrator first movement stands in the journal" "{\"event\": $first}"
fi
silent "no orchestrator event yet" '{}'