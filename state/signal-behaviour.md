# Signal — the system as it behaves

The behavioural account of the live signal system:
what each piece does, traced from the running
deployment's own records (read-only Audit,
2026-12-26, specimens named per chain). This page
describes the system as it stood at that read, and
where that differs from the design of record in
`design/signal.md` and its siblings. It is a state
record, not a design: the findings stand filed as
their own cards (GR #2043–#2048, #2046, #2047,
#2012), and this page is their account's home.

**The pieces standing at the read:** the laptop
serve's domain writer (webhook intake), the VM's
runtime poller and queue poller, the three domain
consumers (router, reconciler, wiring), the serve's
presentation refresher (generation 12,034 at the
read, advancing every few seconds), and the
database's own triggers — `domainread_notify` on
every domain table, the history twins' closers,
the parentage triggers. Base counts: issues 934,
pull_requests 927, workers 70 (54 finished, 16
open), deliveries 90, wake_entries 113. Designed
grounds standing at zero rows, every one:
assignments, standing_relations, work_records,
relay_entries, reconciler_corrections,
surface_observations, flag_stops, worktree_queue,
sanitized_texts.

## Chains that end where they should

- **A claim.** Write → BoardRouter delivery →
  relay → read-back → delivered mark: 32 seconds
  end to end on the specimen (DepthDriver #1850);
  all 90 deliveries in the table stand delivered.
- **A prerequisite ending.** A blocker closing is
  a delivered event to the dependent's desk
  (delivery 81's form).
- **Parentage.** Attach and detach write the row,
  the trigger maintains the level, and the derived
  grouping matches the board's membership exactly
  (GR #2020: 21 members at the read).
- **The presentation heartbeat.** Every write's
  NOTIFY lands as a recomposed state; the
  generation count advances continuously.

## Chains that stop early, or fire into nothing

- **A new issue** is pictured and grouped, and
  nothing further: no routing, no claim draw (the
  assignments ground is empty), no wake.
- **A PR opened from outside the seats** writes a
  wake entry that is never disposed — **all 113
  wake entries stand undisposed** (96 outside-pr,
  17 blocker-card) — and the router's desk join
  (`standing_relations`, 0 rows) routes it nowhere.
- **A worker finishing** flips its row to
  `finished` with `exit_state` NULL and writes no
  work record (`work_records` 0 rows); the
  RefillConsumer has no runner, so the freed seat
  is refilled by a desk's hand, or not at all.
- **A check completing** folds into the PR row's
  `checks` JSON and is pictured only — red or
  green, it is no piece's occasion to act.
- **A standing condition** is a view, pictured and
  woken by nothing: the WiringConsumer stands
  unarmed (all four trigger rows `config {}`, 0
  watched clauses), `reconciler_corrections`
  stands at 0 rows ever, and the one live
  condition kind is `died-unexpectedly` (9 rows).
- **A blocked-by beginning** writes five wake rows
  (specimen: DepthDriver #2876), none disposed,
  while the current row's `blocked_by` holds a
  single internal id that cannot represent the
  five.

## Absences — the absence is the finding

- **A comment landing has no chain at all.** The
  hooks carry `issue_comment`; the layer holds no
  comment record of any kind. The chain was never
  built.
- **An attempted or refused claim writes
  nothing** — no record, no wake; the failure mode
  is silence.
- **A push** shows effects only (head moves, check
  updates); the event itself leaves no row.
- **Five designed grounds stand at 0 rows** —
  surface_observations, flag_stops, worktree_queue,
  relay_entries, sanitized_texts: their events have
  never occurred in the live system, because the
  pieces that would write them have no live path.
