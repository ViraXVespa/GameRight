#!/usr/bin/env bash
# The desk wake hook (GR #1309's form, GR #1409's shape):
# carry the layer's standing wakes routed to a desk to that
# desk's chat. One generic script stands behind every desk's
# hook definition; the definition's own script name keys the
# desk it serves.
#
# Re-pointed by GR #2897 from the retired journal tail to the
# serve's composed wake read: the credentialed /state
# document's wake_entries member, each row carrying the desk
# the route derivation (GR #2201) names as its consumer. The
# hook wakes its desk's chat when an undisposed wake routed
# to that desk stands past its cursor.
#
# Re-pointed by GR #2928 from the local SSH forward to the
# route the serve itself publishes: the credentialed /state
# over the Tailscale HTTPS route. The design of record
# carries no SSH anywhere in the signaling system (the
# Author, 2026-12-30: "Why would you need ssh for any part of
# the signaling system...?") — the forward was an accretion
# from the deployment's earlier form, the hooks' local read
# hung off the laptop serve's local port, and its outages
# (the unsupervised keeper, then a supervised unit
# crash-looping on a proxy environment variable) were the
# accretion's price. The signed credentialed form is
# unchanged; only the route moved. The local 18790 route
# stands retired with this re-pointing.
#
# The read presents the VM's enrolled surface credential: the
# signed headers come from the deployment venv's
# gameright.core.surfacecredential in the act — the module
# whose main exists, in its own words, for a shell caller such
# as the wake hook — and are never printed or logged. The
# journal's shared publish token is retired with the tail.
#
# A read that fails — the serve unreachable, a refusal or a
# non-200 answer, an unparseable answer, or a 200 answer
# carrying no wake_entries member (the credentialed read did
# not stand) — is counted in the hook's state; at 3
# consecutive failures the failure itself wakes the desk's
# chat, named, and re-announces every 10 further failures
# (GR #2897: a wake route that cannot fail silently — six
# days of unanimous silent failure, 2026-12-24 to the lapse
# Audit, is the specimen priced against). A successful read
# resets the count. Silence is only ever the healthy verdict:
# a poll that read the layer and found nothing for its desk.
#
# State stands in ~/hooks/state/<hook>-layer.json:
# {carried_through: the highest wake id carried to the chat,
#  failures: consecutive failed reads}. A first stand carries
# the standing population as a census (GR #2897's design
# act): one wake naming what stands routed to the desk, its
# newest 25 rows carried whole, the cursor then at the
# head — the backlog is the desk's own triage on arrival,
# and history after the census is carried as it comes.
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

ID="${HATCH_HOOK_ID:?HATCH_HOOK_ID is unset}"
case "$ID" in
  staffing-wake-gameright)   CONSUMER="GameRight";       DESKCHAT="the GameRight desk" ;;
  staffing-wake-depthdriver) CONSUMER="DepthDriver";     DESKCHAT="the DepthDriver desk" ;;
  staffing-wake-wdb)         CONSUMER="WhatDwellsBelow"; DESKCHAT="the WhatDwellsBelow desk" ;;
  staffing-wake-main)        CONSUMER="ViraXVespa";      DESKCHAT="the Main Chat desk" ;;
  *) log "wake hook serving an unknown desk" "{\"hook\": \"$ID\"}"; silent "unknown wake hook id: $ID" '{}' ;;
esac

DEPLOY="$HOME/workspace/coordination/signal-deployment"
STATE="$HOME/hooks/state/$ID-layer.json"
ENDPOINT="https://vincentv-laptop.tail34b98c.ts.net"
BATCH=25
FAIL_BOUND=3

write_state() {
  [ "${HATCH_HOOK_DRY_RUN:-0}" = "1" ] && return 0
  printf '{"carried_through": %s, "failures": %s}\n' "$1" "$2" > "$STATE"
}

fail_read() {
  local species="$1" failures=0 carried=0
  if [ -f "$STATE" ]; then
    failures="$(jq -r '.failures // 0' "$STATE" 2>/dev/null || echo 0)"
    carried="$(jq -r '.carried_through // 0' "$STATE" 2>/dev/null || echo 0)"
  fi
  failures=$((failures + 1))
  write_state "$carried" "$failures"
  log "wake read failed ($DESKCHAT)" "{\"failures\": $failures}"
  if [ "$failures" -eq "$FAIL_BOUND" ] || { [ "$failures" -gt "$FAIL_BOUND" ] && [ $(( (failures - FAIL_BOUND) % 10 )) -eq 0 ]; }; then
    wake "wake route failure: $ID cannot read the layer ($species; $failures consecutive failed reads)" "{\"failure\": {\"hook\": \"$ID\", \"route\": \"GET /state (credentialed wake read) at $ENDPOINT\", \"species\": \"$species\", \"consecutive_failures\": $failures}}"
  fi
  silent "wake read failed ($species); failure $failures counted" '{}'
}

CFG="$(mktemp)"; BODY="$(mktemp)"; HDRS="$(mktemp)"
trap 'rm -f "$CFG" "$BODY" "$HDRS"' EXIT

if ! "$DEPLOY/domain-venv/bin/python" -m gameright.core.surfacecredential muse > "$HDRS" 2>/dev/null; then
  fail_read "the surface credential did not stand"
fi
grep -q '^Authorization:' "$HDRS" || fail_read "the surface credential did not stand"
while IFS= read -r line; do [ -n "$line" ] && printf 'header = "%s"\n' "$line"; done < "$HDRS" > "$CFG"
code="$(curl --silent --max-time 60 -o "$BODY" -w '%{http_code}' -K "$CFG" "$ENDPOINT/state" 2>/dev/null)" || fail_read "serve unreachable"
[ "$code" = "200" ] || fail_read "serve answered HTTP $code"
jq -e '.state.wake_entries' "$BODY" > /dev/null 2>&1 || fail_read "the answer carried no wake_entries member"

if [ ! -f "$STATE" ]; then
  census="$(jq -c --arg c "$CONSUMER" '
    (.state.wake_entries // []) as $w
    | ([ $w[] | select(.open and .consumer == $c) ]) as $mine
    | {census: {
        standing: ($mine | length),
        by_kind: ($mine | sort_by(.kind) | group_by(.kind) | map({key: .[0].kind, value: length}) | from_entries),
        newest: ($mine | sort_by(.id) | .[-25:] | map({id, kind, subject, issue_ref, pull_request_ref, worker_name, refs, entered_at})),
        head: ($w | map(.id) | max // 0)}}' "$BODY")"
  head_id="$(printf '%s' "$census" | jq -r '.census.head')"
  standing="$(printf '%s' "$census" | jq -r '.census.standing')"
  write_state "$head_id" 0
  if [ "$standing" -gt 0 ]; then
    log "wake census carried ($DESKCHAT)" "{\"standing\": $standing}"
    wake "wake hop re-pointed: $standing standing wake(s) stand routed to $DESKCHAT" "$census"
  fi
  silent "wake census: nothing standing for $DESKCHAT" '{}'
fi

carried="$(jq -r '.carried_through // 0' "$STATE" 2>/dev/null || echo 0)"
prior_failures="$(jq -r '.failures // 0' "$STATE" 2>/dev/null || echo 0)"
out="$(jq -c --arg c "$CONSUMER" --argjson cur "$carried" --argjson batch "$BATCH" '
  ([ .state.wake_entries[] | select(.open and .consumer == $c and .id > $cur) ] | sort_by(.id)) as $new
  | {firings: ($new[:$batch] | map({id, kind, subject, issue_ref, pull_request_ref, worker_name, refs, entered_at})),
     total_new: ($new | length),
     last: (if ($new[:$batch] | length) > 0 then ($new[:$batch] | last | .id) else $cur end)}' "$BODY")"
count="$(printf '%s' "$out" | jq -r '.firings | length')"
last="$(printf '%s' "$out" | jq -r '.last')"
total_new="$(printf '%s' "$out" | jq -r '.total_new')"
write_state "$last" 0
if [ "$prior_failures" -ge "$FAIL_BOUND" ]; then
  log "wake read recovered ($DESKCHAT)" "{\"after_failures\": $prior_failures}"
fi
if [ "$count" -gt 0 ]; then
  log "layer wakes sighted ($DESKCHAT)" "{\"count\": $count, \"total_new\": $total_new}"
  wake "layer wake: $count wake(s) routed to $DESKCHAT" "{\"firings\": $(printf '%s' "$out" | jq -c '.firings'), \"standing_behind\": $((total_new - count))}"
fi
silent "no wakes for $DESKCHAT this poll" '{}'
