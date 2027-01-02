#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

DIR="$HOME/workspace/coordination/signal-deployment/systemd"

units_out="$(bash "$DIR/install-boot-units.sh" status 2>/dev/null || true)"
shims_out="$(bash "$DIR/boot-shims.sh" status 2>/dev/null || true)"

drift=""
while IFS= read -r line; do
  case "$line" in
    *"link=missing"*|*"link=wrong"*|*"enabled=not-found"*|*"enabled=disabled"*|*"active=inactive"*|*"active=failed"*)
      drift="${drift}${line}
" ;;
  esac
done <<< "$units_out"
while IFS= read -r line; do
  case "$line" in
    *"link=missing"*|*"link=wrong-target"*|*"resolves=no"*)
      drift="${drift}${line}
" ;;
  esac
done <<< "$shims_out"

if [ -z "$drift" ]; then
  rm -f "$HATCH_HOOK_STATE_DIR/drift_hash" "$HATCH_HOOK_STATE_DIR/drift_since" 2>/dev/null || true
  silent "boot estate stands: all seven services linked, enabled, active; shims resolve" '{}'
fi

hash="$(printf '%s' "$drift" | sha256sum | cut -d' ' -f1)"
prev_hash="$(cat "$HATCH_HOOK_STATE_DIR/drift_hash" 2>/dev/null || echo none)"
prev_since="$(cat "$HATCH_HOOK_STATE_DIR/drift_since" 2>/dev/null || echo 0)"
now="$(date +%s)"

if [ "$hash" = "$prev_hash" ] && [ $((now - prev_since)) -lt 3600 ]; then
  silent "same boot drift already reported within the hour; recovery wake stands" '{}'
fi

printf '%s' "$hash" > "$HATCH_HOOK_STATE_DIR/drift_hash"
printf '%s' "$now" > "$HATCH_HOOK_STATE_DIR/drift_since"
log "boot drift detected" "$(printf '%s' "$drift" | jq -R -s '{drift: .}')"
wake "VM boot drift: deployment units or tool shims missing after a replacement" "$(printf '%s' "$drift" | jq -R -s '{drift: .}')"