#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"
out=$(gh pr checks 1977 --repo ViraXVespa/GameRight 2>/dev/null || true)
if [ -z "$out" ]; then
  log "checks fetch failed" '{}'
  silent "fetch inconclusive" '{}'
fi
pending=$(awk -F'\t' '$2=="pending" {c++} END {print c+0}' <<<"$out")
fails=$(awk -F'\t' '$2=="fail" {c++} END {print c+0}' <<<"$out")
pass=$(awk -F'\t' '$2=="pass" {c++} END {print c+0}' <<<"$out")
skip=$(awk -F'\t' '$2=="skipping" {c++} END {print c+0}' <<<"$out")
log "board read" "{\"pass\":$pass,\"fail\":$fails,\"pending\":$pending,\"skipping\":$skip}"
if [ "$pending" -eq 0 ]; then
  disable_after_run
  wake "PR 1977 board settled" "{\"pass\":$pass,\"fail\":$fails,\"skipping\":$skip}"
fi
silent "board still running" "{\"pending\":$pending}"