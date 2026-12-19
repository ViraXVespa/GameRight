---
id: open-defects
date: 2026-12-19
kind: open-defects
sources:
  - written for this packet from GitHub issues GR #1346, GR #1354, GR #1365, GR #1356, GR #1377 (read 2026-12-19)
  - deployment coordinates and routes are held per index.yaml; the defects are stated at contract level
---

# The open defects standing — the freshness chain

Four defects stand open against the system at assembly,
all claimed and in flight at the GameRight desk. They
form one chain, in this order: the endpoint answering at
all, the first read's cost, the count's meaning, the
reconciler's survival. A feasibility answer should be
read against them: they are what a Grok reader or
emitter would meet **today**, before any question of
Grok's own tooling.

## GR #1346 — the endpoint's /health latency at live scale

At the journal's standing scale (~90,000 events), the
endpoint's `/health` answer — ~40 bytes — took ~19s on
average across a measured series (eight calls, ~155s
combined; one exceeded a 30s timeout and returned
empty). The time is endpoint-side: its request queue
and per-request work under the live request mix (state
computations, tail folds), not path latency. Consumers'
health probes carry deadlines of seconds (one poller's
probe allows 8s inside a 45s window); at ~19s a healthy
answer, every attempt times out and the consumer's
cycle **refuses a live endpoint**. The cure commissioned:
the endpoint's service form at live scale — health and
the standing reads answering within the consumers'
legitimate deadlines under the live request mix. The
consumers' deadlines are not the cure's moving part.

*For a Grok reader today:* a poll cycle against this
endpoint can refuse even though the journal is up; the
refusal is the endpoint's latency, not the reader's
failure.

## GR #1354 — the initial view: 0.5 seconds, tops

The Author's correction (2026-12-19 05:34, verbatim):
"Oh, and I think you're still messing up the SQL stuff.
The initial view should be like... 0.5 seconds. Tops."
Measured in the act: `GET /state` took **22.3s total,
12.6s to first byte, 7,365,859 bytes** at ~90k events.
The build had fused two different things into the first
call: the **initial view** (what the first screen
shows) and the **whole state record** (every worker
record including finished, the full monitor series) —
computed over the journal's whole window per call, so
the cost grows with every event. The build commissioned:
the initial view as its own bounded read, ≤0.5s at live
scale, the remainder following behind it in the delta
form that already exists. Her figure is the bar.

*For a Grok reader today:* the first `/state` read pays
whole-journal cost. The bounded form is the contract's
intent; the fused form is what stands.

## GR #1365 — the page's WORKERS count counts machinery

Her witness finding (2026-12-19 06:16): the page read
"WORKERS 20"; she asked, "Are there actually 20 workers
running right now?" They were not. The journal's open
set at that read: **12 entries** — and five of the
twelve were stale: started 9–11 hours earlier with no
finish landed. The page's 20 folds the deployment's own
machinery nodes (pollers, router, watcher, boot
recovery) into the same number as desk workers. The
ask, in two halves: the count's definition (machinery
nodes are not workers; the state record keeps the two
sets distinct) and the stale entries' disposition
(reconciled from the runtime's record, or visibly aged
rather than counted as running). Acceptance: at a
stated instant the header's number equals the journal's
live desk-worker open set, verified by an independent
read. (The count half of this build rides with
GR #1354's.)

*For a Grok reader today:* the header count is not the
open set; the journal's own fold is the true read.

## GR #1356 — the reconciler dies solo on a cadence

The signal-reconciler — the component that derives
flags and reconciles the journal against the boards —
has died solo four times in one morning (2026-12-19:
04:05, 05:05, 05:07, 05:41 CST): registered, enabled,
**inactive**, no machine replacement. Recovery is
mechanical and proven (a supervisor restarts it within
a minute); **the deaths are not explained** — the record
does not say whether it exited clean or its restart
path gave up, and a refused cycle at the endpoint gate
(GR #1346's latency class) is the standing suspect, not
the diagnosis. The ask: diagnose from the unit's own
records at the four timestamps; the cure follows the
diagnosis. Acceptance: the diagnosis stated from the
record, the cure landed, and four hours afterward with
zero solo deaths. No reconciler cycle had completed
since the last restart at the morning's reads — which
is why the stale-entry reconciliation GR #1365 needs
has not run.

*For a Grok reader today:* derived signals (flags,
reconciliations) can lag or stand stale while reported
and observed events still flow; the journal itself is
not the failing part.

## Behind the chain

GR #1377 (the 🤦 livestream feature, 06) is staged
behind this chain by its own filing: the chain restores
the data the mode displays. GR #1315's closing read
waits on two quiet hours after #1346 lands; GR #1230's
deployment read-back waits on the reconciler's first
completed cycle on the cured code, which waits on
#1346. The chain is the desk's first order of work —
the page is the Author's eyes, and the freshness chain
is what makes its picture current.
