#!/usr/bin/env bash
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

# GR #3051's on-need pull trigger, cured under the SQL
# Design desk's verdict (GR #3051, comment 8278830450):
# the trigger read is a targeted set read of the
# bounded form over the FULL set — the bounded
# died-unexpectedly instances of standing_conditions
# whose workers stand open, the detection cycle's own
# query — asked of the layer directly over a tunnel
# this poll stands and retires (the redesign's standing
# form for direct SQL). The read never touches the
# /state composition: its conditions member is the
# page's noticing window, a presentation truncation
# (the newest ten instances per kind), and no machine
# consumer reads a presentation window as its field of
# vision. The window's starvation was structural: a
# bounded instance's since is its worker's last
# movement, hours old by construction (a worker
# pictures only after two hours of silence), while a
# died instance's since is minutes old at a landing —
# ten died instances closed the window to every
# bounded one, permanently, and the pull's own
# landings mint the died form. The woken driver
# re-reads the standing set whole at its stand, so an
# instance is judged on the wake any newer instance
# earns. The first poll baselines silently over the
# standing set — the backlog standing at the hook's
# birth is main's to clear, not the driver's to wake
# on. Dry runs compute the same decision and write no
# state.

STATE="$HATCH_HOOK_STATE_DIR/seen_instances"
DEPLOY="$HOME/workspace/coordination/signal-deployment"
DRY="${HATCH_HOOK_DRY_RUN:-0}"

tunnel_pid=""
retire_tunnel() {
  if [ -n "$tunnel_pid" ]; then
    kill "$tunnel_pid" 2>/dev/null || true
    tunnel_pid=""
  fi
}
trap retire_tunnel EXIT

port_answers() {
  (exec 3<>"/dev/tcp/127.0.0.1/15432") 2>/dev/null
}

if ! port_answers; then
  ssh -F "$HOME/.ssh/config" -N \
    -o ServerAliveInterval=30 -o ServerAliveCountMax=3 \
    -o ExitOnForwardFailure=yes -o BatchMode=yes \
    -L 15432:127.0.0.1:5433 vira-laptop &
  tunnel_pid=$!
  stood=0
  for _ in $(seq 1 40); do
    if port_answers; then stood=1; break; fi
    sleep 0.5
  done
  if [ "$stood" != "1" ]; then
    log "tunnel did not stand" '{}'
    silent "the pull's tunnel to the layer did not stand; nothing concluded" '{}'
  fi
fi

read_out="$(
  cd "$DEPLOY" && set -a && . ./domain-pg.env && set +a && \
  ./domain-venv/bin/python - <<'PYEOF'
import os, sys, time
import psycopg
from psycopg.rows import dict_row

started = time.perf_counter()
try:
    with psycopg.connect(os.environ["GAMERIGHT_DOMAIN_DSN"],
                         row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT c.key, c.since FROM standing_conditions c"
                " JOIN workers w ON w.id = c.row_id"
                " WHERE c.condition = 'died-unexpectedly'"
                " AND c.\"table\" = 'workers'"
                " AND w.standing = 'open'"
                " ORDER BY c.row_id")
            rows = cur.fetchall()
except Exception as exc:
    print(f"read failed: {exc}", file=sys.stderr)
    sys.exit(1)
elapsed_ms = (time.perf_counter() - started) * 1000.0
for row in rows:
    print(f"{row['key']}|{row['since'].isoformat()}")
print(f"#read {elapsed_ms:.1f} {len(rows)}")
PYEOF
)" || {
  log "bounded set read failed" '{}'
  silent "the layer did not answer the bounded set read; nothing concluded" '{}'
}

read_line="$(printf '%s\n' "$read_out" | grep '^#read ' || true)"
current="$(printf '%s\n' "$read_out" | grep -v '^#read ' | sort -u || true)"

if [ ! -f "$STATE" ]; then
  if [ "$DRY" != "1" ]; then
    printf '%s\n' "$current" > "$STATE"
  fi
  count="$(printf '%s' "$current" | grep -c . || true)"
  silent "baselined over the standing bounded instances ($count in the full set); wakes fire on new instances only" '{}'
fi

new="$(comm -13 <(sort -u "$STATE") <(printf '%s\n' "$current" | sort -u) || true)"
if [ "$DRY" != "1" ]; then
  printf '%s\n' "$current" > "$STATE"
fi

if [ -z "$new" ]; then
  silent "no new bounded died-unexpectedly instance in the full set" '{}'
fi

payload="$(printf '%s' "$new" | jq -R -s '{instances: [split("\n") | .[] | select(length > 0) | split("|") | {worker: .[0], since: .[1]}]}')"
log "new bounded instances" "$(printf '%s' "$payload" | jq -c --arg read "$read_line" '. + {read: $read}')"
wake "new bounded died-unexpectedly instance(s): a worker stands open with no sign of life past the stale age" "$payload"
