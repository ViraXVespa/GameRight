#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"
state_file="$HATCH_HOOK_STATE_DIR/seen.tsv"
touch "$state_file"
resp=$(gh api "repos/ViraXVespa/GameRight/pulls?state=open&per_page=50" 2>/dev/null) || { log "fetch failed" '{}'; silent "fetch inconclusive" '{}'; }
events=""
while IFS=$'\t' read -r num ref title draft; do
  [ -z "${num:-}" ] && continue
  state="ready"; [ "$draft" = "true" ] && state="draft"
  prev=$(awk -F'\t' -v n="$num" '$1==n {print $2}' "$state_file")
  if [ -z "$prev" ]; then
    printf '%s\t%s\n' "$num" "$state" >> "$state_file"
    events="${events} new-$state #$num ($ref);"
    log "new bot PR" "{\"number\":$num,\"branch\":\"$ref\",\"state\":\"$state\"}"
  elif [ "$prev" = "draft" ] && [ "$state" = "ready" ]; then
    awk -F'\t' -v n="$num" 'BEGIN{OFS="\t"} $1==n {$2="ready"} {print}' "$state_file" > "$state_file.tmp" && mv "$state_file.tmp" "$state_file"
    events="${events} ready #$num ($ref);"
    log "bot PR ready" "{\"number\":$num,\"branch\":\"$ref\"}"
  fi
done < <(jq -r '.[] | select(.head.ref | startswith("bot/")) | "\(.number)\t\(.head.ref)\t\(.title)\t\(.draft)"' <<<"$resp")
if [ -n "$events" ]; then
  wake "Grok Bot PR event on GameRight" "{\"events\":\"$events\"}"
fi
silent "no bot PR events" '{}'