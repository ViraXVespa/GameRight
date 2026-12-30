#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

STATE_DIR=~/hooks/state
mkdir -p "$STATE_DIR"
STATE="$STATE_DIR/repo-flatline.json"

now=$(date +%s)
latest=0
ok=1
for repo in DepthDriver GameRight WhatDwellsBelow; do
  pushed=$(gh api "repos/ViraXVespa/$repo" --jq .pushed_at 2>/dev/null) || ok=0
  updated=$(gh api "repos/ViraXVespa/$repo/issues?state=all&sort=updated&direction=desc&per_page=1" --jq '.[0].updated_at // empty' 2>/dev/null) || ok=0
  for ts in $pushed $updated; do
    [ -n "$ts" ] || continue
    ep=$(date -d "$ts" +%s 2>/dev/null) || continue
    if [ "$ep" -gt "$latest" ]; then latest=$ep; fi
  done
done

if [ "$ok" -eq 0 ] || [ "$latest" -eq 0 ]; then
  log "repo-flatline read inconclusive" '{}'
  silent "read inconclusive" '{}'
elif [ $(( now - latest )) -le 3600 ]; then
  age=$(( now - latest ))
  if [ "${HATCH_HOOK_DRY_RUN:-0}" != "1" ]; then
    printf '{"last_fire":0,"episode":""}' > "$STATE"
  fi
  silent "repos moved ${age}s ago" "{\"age_secs\":$age}"
else
  age=$(( now - latest ))
  last_fire=0
  episode=""
  if [ -f "$STATE" ]; then
    last_fire=$(jq -r '.last_fire // 0' "$STATE")
    episode=$(jq -r '.episode // ""' "$STATE")
  fi
  since=$(date -d "@$latest" --iso-8601=seconds)
  if [ "$episode" = "$latest" ] && [ $(( now - last_fire )) -lt 14400 ]; then
    silent "flatline episode already flagged" "{\"age_secs\":$age}"
  else
    if [ "${HATCH_HOOK_DRY_RUN:-0}" != "1" ]; then
      printf '{"last_fire":%s,"episode":"%s"}' "$now" "$latest" > "$STATE"
    fi
    wake "No movement on DepthDriver, GameRight, or WhatDwellsBelow for over an hour" "{\"flat_secs\":$age,\"last_movement\":\"$since\"}"
  fi
fi