# Signal: the movement-signaling module

For teams running several agents at once, whose coordination
otherwise depends on someone noticing movement, remembering it,
and relaying it to the seat it belongs to. The signal module
watches the movement that already happens in the systems of
record — GitHub issues, PRs and CI, the GPU queue, worker
runtimes, the gates registry, a review surface's flags — and
pushes the right signal to the right seat at the moment it
happens.

The module is **excludable**: it ships as its own distribution
(`gameright-signal`), core never imports it, and an install
without it simply has no `signal` group. A solo developer in a
single session needs none of it and pays nothing for it.

```console
$ gameright signal setup --root DEPLOY --repos OWNER/REPO --agents orchestrator,worker-a
$ gameright signal serve --deployment DEPLOY
$ gameright signal publish worker.started --summary "..." --url http://HOST:PORT --token TOKEN
$ gameright signal emit started --worker ID --issue OWNER/REPO#NNN --line "..." --deployment DEPLOY
$ gameright signal tail --deployment DEPLOY
```

## The journal is the record

Every movement lands in an **append-only, hash-chained journal**
(SQLite, the store settled by prototype measurement) as an event
in a fixed envelope: type, the time it happened and the time it
was observed, its provenance (`reported`, `observed`, `derived`),
the source record's identity and hash, and a summary. There is
**no current-state database**: any signal that needs current
state resolves it live from the source at handling time, and if
the journal and the source ever disagree, the source wins and
the journal gets a correction event. History is never edited.

An event may also carry a **viewer line** (the `line` field):
at most 15 words of plain language for an outside viewer,
written by the worker doing the work at the moment of movement —
on a worker lifecycle, a field of the `worker.started` /
`worker.finished` emission itself (the dispatch/finish wrapper,
`gameright signal emit started --line "..."`), never a separate
act and never written by anyone else on the worker's behalf. The envelope
holds the words verbatim and refuses a line over the limit
rather than trimming it. Where no line was authored, the served
item may carry one **extracted** from the source text the event
denominates — a heading or bold lead the source wrote, or the
human-written title its opening movement carries, in each case
its first sentence cut at a clause boundary — and the served
item names the line's provenance (`line_source`: `authored` or
`extracted`) beside it, so a fallback line is never dressed up
as an authored one. The adapters' manufactured labels (a
comment-by line, a claim record, a CI rollup) denominate no
source text and yield no line: extraction preserves the
source's own words, and a label was never written for a viewer.
No model stands anywhere in that path; a source that cannot
yield a clean line inside the limit yields none.

An event may likewise carry a worker's **work label** (the
`label` field): the worker's own words for the work in its
hands, riding its `worker.started` emission (the script
reader derives it from the worker's own task brief). The
board denominates a worker's name from the label where one
stands — the raw session identifier in the `worker` field is
for joins in the feed, never for a viewer's eye.

An event may likewise carry a worker's **GUIP phase** (the
`phase` field, #1079): the step of the work loop the worker
stands in — `gather`, `understand`, `implement`, or `prove`
— stated by the worker itself on its lifecycle emissions
(`gameright signal emit started --phase ...`): its started
states the step it takes the work up in, its finished the
step the work ended in. The field is optional and additive —
an emission without one is complete as it stands, a phase
outside the four steps is refused in plain words at every
door, and nothing infers a phase from silence: the phase is
the worker's own signal, or it is not in the journal at all.

The board reads a standing worker's phase in two kinds,
named apart wherever the read stands (its flyout names
which): a **stated** phase is the worker's own, from its
standing lifecycle; a **derived** phase is the board's
coarse read of a worker that stated none, computed from
what the journal can see — a PR standing in review for the
work reads `prove`; the worker's own movement on its work
past its start reads `implement`; a worker that has only
started reads `gather`. The derivation never names
`understand`: that step is the worker's alone to state,
and a board that derived it would be claiming a step it
cannot see. On the board a worker's distance from its desk
reads its phase — Gather nearest the desk, then Understand,
then Implement, Prove farthest, banded down the desk's own
column — and the working motion breathes in a per-phase
character (the breathe quickens and deepens as the loop
advances: Gather slowest and shallowest, Prove quickest
and deepest), thinning to the one standing motion under a
deep fit, in the fit's own order.

A worker's **door** — the dispatch batch its work belongs
to, the deconfliction line it was dispatched along — is
**not in the journal**, and the board does not draw the
door/job groupings, because there is nothing in the record
to draw them from (#1080). What the record carries for a
worker is its desk, the issue its dispatch anchored on
(`refs.issue_ref` — its job), its label, its phase, and the
agent that spawned it; no event field, no reference, and no
brief line in the dispatch form denominates the batch a
worker was dispatched in, and grouping by the one dispatch
fact the record does carry — the issue — groups nothing:
across the live journal at the read that denominated this,
exactly one issue had ever carried more than one worker,
and it carried them in sequence, never standing together.
A grouping drawn from that would be a display invention,
and the Author's direction is the opposite: the groupings
are the dispatch structure's own lines, or they are not
drawn. The cure is a supply, denominated here so the
grouping build can stage against it when it stands: the
dispatching desk states the door on the worker's lifecycle
emissions — an optional `door` field, in the `phase`
field's form, stated by the dispatcher and never inferred
— carried by the dispatch wrapper and derived by the
script reader at the spawn join where the brief denominates
one. Until that supply stands, a desk's workers stand
ungrouped in its column, each under its own number tag:
the absence is the record's, stated, not papered over.

## The pieces

- **Adapters** translate each source's movement into envelope
  events: GitHub (webhook-first; polling is the reconciliation
  fallback only, and issue and review comments are in the
  subscribed set), the GPU queue (job lifecycle and the two
  tenant conditions — idle, and busy only with verification
  while productive work waits), worker runtimes, the gates
  registry, and the flag surface. The principal's comment is a
  first-class event type of its own.
- **The worker runtime** runs two deliberately redundant paths.
  Desks report through the shipped dispatch/finish wrapper
  (`gameright signal emit`), which appends one record per act
  to the deployment's emissions file; the runtime adapter's
  intake tails that file. The observed path cross-checks it
  against the runtime's own record through a live source —
  the session-file source reads the transcripts the runtime
  writes (one folder per agent under a configured root),
  joining parentage from the parents' own spawn records and
  finishes from their completion handoffs, with per-file
  cursors as the read's frontier. A worker the reported path
  missed still starts, finishes, or is named heartbeat-lost
  from the observed record; the same movement derived by both
  paths keys identically and fires once.
- **The router** dedupes on each event's source identity, orders,
  live-resolves before acting, runs the timers (claim stalls,
  flag ageing, question deadlines, a green PR gone quiet), and
  applies the duplicate guard and the gate check before any
  dispatch. Its actuators are **notify-only**: they prepare the
  exact dispatch packet and signal the responsible seat; they do
  not fire.
- **The reconciler** replays the journal against the live
  sources, appends correction events for divergence, flags
  proof-less closures, and runs the **lost-waits census** as its
  standing measurement: open items whose wait is declared
  somewhere but not carried on the item's own face.
- **The measures** ship with the core: movement latency, lost
  waits, signal coverage, and coordination cost per landing —
  the instrumentation an efficiency benchmark reads, built in
  from the start rather than bolted on.
- **Derived signals** evaluate a condition read from the
  records on a caller's cadence — the pool-staffing signal
  fires when a pool's open worker set stands below its
  standing order while buildable work stands unstaffed. Their
  episode arithmetic is one **sustained-condition primitive**:
  a condition denominated with a hold fires once per episode,
  at the first read where the condition has stood continuously
  for the hold, carrying that read's evidence, and then
  latches until the condition clears. The primitive owns only
  the timing and latching; the watching stays the caller's,
  and a firing is a payload the caller answers — it actuates
  nothing.
- **The board-state reconciler** (`signal board-reconcile`)
  maintains the boards' triage state itself, so it does not
  decay between audits: run on a cadence or woken on an
  issue-close event, it reads the open set's labels, faces, and
  native blocked-by links and computes two sets. The
  **reconcile set** is the mechanically certain case — a
  `blocked` label whose native blockers have all closed and
  whose face names no other bar — and under `--apply` the
  label is removed and the act recorded on the face. The
  **flag set** is the judgment residue, posted on the face for
  the desk's cure: a `blocked` label with no link and no bar
  named, a spent link whose face's stated bar has moved on,
  and a filing carrying no triage state past a denominated
  grace window (24 hours by default). Computing and applying
  are separate acts; without `--apply` the run only reports,
  and a flag is never re-posted while the state it was
  computed from stands unchanged.

## The conventions

The signals run on four conventions carried on the issues
themselves, in key:value prose any reader can parse: **claim
records** (who holds the work, what movement is expected, by
when), **successor declarations** (what fires when this lands,
and on which trigger), **proof packets** (what proves the work,
and where the proof stands), and **decision packets** (the
question, the options, the recommendation, the default, the
deadline — a default applies and is recorded; a reserved packet
only escalates). Waits are carried on an item's face with the
standing labels — `blocked`, `needs-design-decision`,
`awaiting-verdict`, `waiting-external` — which is what makes the
census a measurement instead of an opinion.

## Setup is a shipped surface

A deployment stands up from the package's own routes alone
(`gameright signal setup` with no arguments prints the steps):
the journal, per-agent publish tokens (stored only as hashes;
the authenticated agent becomes each event's ingress), the
webhook secret, and the deployment's own declarations — the
display timezone signal times render in, and the receiver flag
signals route to. The printed steps also stand the
worker-runtime path up from the same routes: the emit wrapper
for the desks' reports, and the adapter wiring (emissions file
in, session-file source as the cross-check, journal as sink) a
deployment drives on its own cadence. The same endpoint serves
the journal's live tail read, so a page fetches movement at
view time, seconds fresh, straight from the store the webhook
intake appends to.
