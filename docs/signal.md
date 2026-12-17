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

## The pieces

- **Adapters** translate each source's movement into envelope
  events: GitHub (webhook-first; polling is the reconciliation
  fallback only, and issue and review comments are in the
  subscribed set), the GPU queue (job lifecycle and the two
  tenant conditions — idle, and busy only with verification
  while productive work waits), worker runtimes, the gates
  registry, and the flag surface. The principal's comment is a
  first-class event type of its own.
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
signals route to. The same endpoint serves the journal's live
tail read, so a page fetches movement at view time, seconds
fresh, straight from the store the webhook intake appends to.
