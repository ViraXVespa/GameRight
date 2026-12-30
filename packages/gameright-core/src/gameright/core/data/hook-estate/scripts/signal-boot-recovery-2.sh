#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

ENSURE_SCRIPT="$HOME/workspace/coordination/signal-deployment/systemd/install-boot-units.sh"
SHIM_SCRIPT="$HOME/workspace/coordination/signal-deployment/systemd/boot-shims.sh"

STATUS_OUT="$("$ENSURE_SCRIPT" status 2>&1 || true)"
# The unit lines carry the link/enabled/active form; the deployment-update
# timer's line carries only active=active, so it is counted by its own form.
# (Cure 2026-12-19: the timer stood inside TOTAL but could never match the
# healthy pattern, so HEALTHY never equalled TOTAL and the silent path
# never fired — every poll woke an agent on a healthy deployment.)
TOTAL="$(printf '%s\n' "$STATUS_OUT" | grep -c '^signal-[^.:]*:' || true)"
HEALTHY="$(printf '%s\n' "$STATUS_OUT" | grep -c 'link=ok enabled=enabled active=active' || true)"
TIMER_OK="$(printf '%s\n' "$STATUS_OUT" | grep -c '^signal-.*\.timer: active=active' || true)"
# The expected unit count is the installer's declared UNITS set, read from
# the installer itself — never a fixed number in this script. A unit whose
# link vanishes leaves no status line at all, so HEALTHY==TOTAL alone cannot
# detect an absence; the declared set is what the count is checked against.
# (Cure 2026-12-22: the fixed floor of 6 outlived two retirements — the
# staffing runner (2026-12-21) and the staffing consumer (the GR #1769
# cutover) — and woke an agent on every poll of a healthy 5-unit deployment.)
EXPECTED="$(sed -n 's/^UNITS="\(.*\)"$/\1/p' "$ENSURE_SCRIPT" | wc -w)"
# The expected timer count likewise reads from the installer: each standing
# timer stands in the installer as its own variable assignment of the form
# XXX=signal-<name> (UPD for the deployment updater; CUP for the corpus
# catch-up's cadence, GR #2488). (Cure 2026-12-28: the fixed expectation of 1
# timer outlived the catch-up timer's landing and woke an agent on every
# poll of a healthy two-timer deployment.)
TIMERS_EXPECTED="$(grep -c '^[A-Z][A-Z]*=signal-' "$ENSURE_SCRIPT" || true)"

SHIM_OUT="$("$SHIM_SCRIPT" status 2>&1 || true)"
SHIM_TOTAL="$(printf '%s\n' "$SHIM_OUT" | grep -c 'resolves=' || true)"
SHIM_OK="$(printf '%s\n' "$SHIM_OUT" | grep -c 'resolves=yes' || true)"

if [ "$EXPECTED" -ge 1 ] && [ "$TOTAL" -eq "$EXPECTED" ] && [ "$HEALTHY" -eq "$TOTAL" ] && [ "$TIMER_OK" -eq "$TIMERS_EXPECTED" ] && [ "$SHIM_TOTAL" -ge 1 ] && [ "$SHIM_OK" -eq "$SHIM_TOTAL" ]; then
  silent "all standing signal units registered and active, the update timer running; the boot shims resolve" '{}'
fi

log "boot drift" "$(jq -n --arg s "$STATUS_OUT" --arg h "$SHIM_OUT" '{status: $s, shims: $h}')"

if [ "${HATCH_HOOK_DRY_RUN:-0}" = "1" ]; then
  silent "dry run: boot drift present, ensure not run" "$(jq -n --arg s "$STATUS_OUT" --arg h "$SHIM_OUT" '{status: $s, shims: $h}')"
fi

ENSURE_OUT=""
if [ "$HEALTHY" -ne "$TOTAL" ] || [ "$TIMER_OK" -ne "$TIMERS_EXPECTED" ]; then
  ENSURE_OUT="$("$ENSURE_SCRIPT" ensure 2>&1 || true)"
fi

SHIM_ENSURE_OUT=""
if [ "$SHIM_OK" -ne "$SHIM_TOTAL" ]; then
  SHIM_ENSURE_OUT="$("$SHIM_SCRIPT" ensure 2>&1 || true)"
fi

wake "signal boot recovery: boot drift found; the ensure acts ran" "$(jq -n --arg s "$STATUS_OUT" --arg e "$ENSURE_OUT" --arg h "$SHIM_OUT" --arg he "$SHIM_ENSURE_OUT" '{before: $s, ensure: $e, shims_before: $h, shims_ensure: $he}')"