#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"
out=$(gh pr view 3129 --repo ViraXVespa/DepthDriver --json state,mergedAt,mergeCommit 2>/dev/null || echo "")
if [ -z "$out" ]; then
  log "read-failed" '{}'
  silent "PR read inconclusive" '{}'
  exit 0
fi
state=$(echo "$out" | jq -r '.state')
if [ "$state" = "MERGED" ] || [ "$state" = "CLOSED" ]; then
  disable_after_run
  wake "DD #3129 PR terminal: $state" "$out"
else
  silent "PR #3129 still $state" "$out"
fi