#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

SWEEPS="$HOME/workspace/audits/value-audit-2026-12-09/cutter/sweeps"
SCRIPT="$HOME/workspace/coordination/library-sweep-actuate.py"

newest_residue() { ls "$SWEEPS"/*-residue.json 2>/dev/null | sort | tail -1; }

summarize() {
  python3 - "$1" <<'PY'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
except Exception:
    print("unreadable")
    sys.exit(0)
parts = []
for k in ("trashed", "held", "stale_flags", "stale_corrections", "stale_suspects", "ambiguous", "home_trashed", "home_held"):
    v = d.get(k) or []
    if len(v):
        parts.append("%s=%d" % (k, len(v)))
if d.get("divergence"):
    parts.append("divergence=present")
print(",".join(parts))
PY
}

if [ "${HATCH_HOOK_DRY_RUN:-0}" = "1" ]; then
  R="$(newest_residue || true)"
  if [ -z "$R" ]; then
    silent "dry run: no residue file stands to evaluate" '{}'
  fi
  S="$(summarize "$R")"
  if [ -z "$S" ]; then
    silent "dry run: newest residue is empty; the hook would stay silent" "$(jq -n --arg r "$R" '{residue_json: $r}')"
  fi
  wake "dry run: newest residue is non-empty ($S); the hook would wake" "$(jq -n --arg r "$R" --arg s "$S" '{residue_json: $r, summary: $s}')"
fi

BEFORE="$(newest_residue || true)"
OUT="$(python3 "$SCRIPT" 2>&1)" && RC=0 || RC=$?
AFTER="$(newest_residue || true)"

if [ "$RC" -ne 0 ]; then
  wake "library sweep script failed with exit $RC" "$(jq -n --argjson rc "$RC" --arg out "$OUT" '{exit_code: $rc, output_tail: ($out | .[-2000:])}')"
fi

if [ -z "$AFTER" ] || [ "$AFTER" = "$BEFORE" ]; then
  wake "library sweep ran but produced no new residue file" "$(jq -n --arg out "$OUT" '{output_tail: ($out | .[-2000:])}')"
fi

S="$(summarize "$AFTER")"
if [ -z "$S" ]; then
  silent "library sweep ran clean; residue empty" "$(jq -n --arg r "$AFTER" '{residue_json: $r}')"
fi

log "sweep residue" "$(jq -n --arg r "$AFTER" --arg s "$S" '{residue_json: $r, summary: $s}')"
wake "library sweep residue non-empty: $S" "$(jq -n --arg r "$AFTER" --arg s "$S" '{residue_json: $r, summary: $s}')"