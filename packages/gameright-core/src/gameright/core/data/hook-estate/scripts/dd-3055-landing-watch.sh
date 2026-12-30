#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"
json=$(curl --fail --silent --show-error --max-time 10 "https://api.github.com/repos/ViraXVespa/DepthDriver/pulls/3055" || true)
if [ -z "${json}" ]; then
  log "fetch failed" '{}'
  silent "fetch inconclusive" '{}'
  exit 0
fi
state=$(printf '%s' "$json" | jq -r '.state // empty')
merged_at=$(printf '%s' "$json" | jq -r '.merged_at // empty')
merge_sha=$(printf '%s' "$json" | jq -r '.merge_commit_sha // empty')
if [ -z "$state" ]; then
  log "no state in response" '{}'
  silent "response inconclusive" '{}'
  exit 0
fi
if [ "$state" = "closed" ]; then
  disable_after_run
  wake "PR #3055 closed" "{\"state\":\"$state\",\"merged_at\":\"$merged_at\",\"merge_commit_sha\":\"$merge_sha\"}"
  exit 0
fi
log "still open" "{\"state\":\"$state\"}"
silent "PR #3055 still open" '{}'