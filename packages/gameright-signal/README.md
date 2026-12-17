# gameright-signal

GameRight's signaling toolset: the excludable movement-signaling
module. It watches the movement that already happens in the systems
of record — GitHub issues, PRs and CI, the GPU queue, worker
runtimes, the gates registry, the studio flag surface — and pushes
the right signal to the right seat at the moment it happens, so
orchestration stops depending on anyone noticing, remembering, and
relaying.

The module is **excludable**: a consumer adopts it per repo or
leaves it out entire. `gameright-core` never imports it; an install
without this distribution simply has no `signal` group. It answers a
multi-agent problem — a solo developer in a single session needs
none of it and pays nothing for it.

**GitHub issues remain the truth.** The layer keeps an append-only
journal of *movement events* (facts that something happened, with
source links and timestamps) and **no current-state database**.
Every signal that needs current state resolves it live from the
source at handling time. If the journal and GitHub ever disagree,
GitHub wins and the journal gets a correction event; history is
never edited.

## What ships here

- **The event journal** (`gameright.signal.journal`) — append-only,
  hash-chained, in the §3.6 envelope (`gameright.signal.envelope`).
- **The four conventions** (`gameright.signal.conventions`) — the
  protocol the signals run on, carried on the issues themselves:
  claim records with declared expectations (§4.1), successor
  declarations (§4.2), proof packets (§4.3), decision packets
  (§4.4).
- **The adapters** (`gameright.signal.adapters`) — GitHub
  (webhook-first; polling is the reconciliation fallback only), the
  GPU queue, worker runtimes, the gates registry, the studio flag
  surface.
- **The router** (`gameright.signal.router`) — dedupe, ordering,
  live resolution, timers, the duplicate guard, and the standing
  order actuators in their notify-only form: they prepare the exact
  dispatch packet and signal; they do not fire.
- **The reconciler** (`gameright.signal.reconciler`) — replays the
  journal against the live sources, appends correction events for
  divergence, flags proof-less closures and stale faces, verifies
  aggregate claims against the board, and runs the lost-waits
  census as its standing measurement.
- **The measures** (`gameright.signal.metrics`) — the
  instrumentation the efficiency benchmark will read, shipped with
  the core rather than bolted on later: movement latency, lost
  waits, signal coverage, coordination cost per landing.
- **Setup** (`gameright signal setup`, and the Setup section below)
  — the shipped setup surface: the system stands up from this
  package's own routes alone.

## Journal store settlement (§13 item 1)

Settled by prototype measurement in the build's first act (GR
#952), on the house VM, 5,000 house-scale events appended to each
candidate store (harness: `tests/measure_journal_stores.py`):

| store | append p50 (ms) | append p95 (ms) | tail-100 (ms) | replay (ms) | verify (ms) | bytes/event |
|---|---|---|---|---|---|---|
| sqlite | 0.061 | 0.123 | 1.5 | 313.2 | 686.1 | 905 |
| jsonl | 2.821 | 66.376 | 15.8 | 177.0 | 311.8 | 635 |

**Decision: SQLite** (WAL mode, `synchronous=FULL`), from Python's
standard library. Its append cost is flat in the journal's size —
the JSONL store's append, which must re-read the tail to extend the
hash chain safely across processes, grows with the file and is
already ~46× slower at the median and ~540× at p95 at only 5,000
events — and its tail reads (the router's steady diet) are ~10×
faster. JSONL remains the journal's export and interchange form
(`gameright signal tail` reads either store; the JSONL store class
ships for deployments that want a text file and accept its append
curve).

**Publish-endpoint authentication: one bearer token per agent.**
Tokens are issued per ingress (`gameright signal setup` issues the
deployment's first ones), stored only as SHA-256 hashes in a
deployment-private file (mode 0600), and verified in constant time
— measured 1.2 µs per verification, noise against any network hop.
The authenticated agent becomes the event's `ingress`; a publisher
cannot claim another agent's name. The scheme is transport-
agnostic by design: the house deployment reaches the endpoint
through a Tailscale Funnel (the route the plan names sufficient);
a hosted deployment fronts the same endpoint its own way. Tokens
are revocable per agent without disturbing any other ingress.

**Confirming measurement (GR #969, Tranche 3)** — the settlement
re-measured with the adapters' real event shapes (envelopes of
471–728 canonical bytes, derived by the GitHub deriver, the queue
differ, and the runtime adapter) at plateaus of 5,000 / 30,000 /
100,000 events (300/day denominated), on the house VM (harness:
`tests/measure_s13_settlement.py`; full record on #969 and the
settlement record on #952):

- **The store confirms.** SQLite's append stays flat in the
  journal's size (p95 50.1 ms at 5,000 events, 88.9 ms at 100,000 —
  inside the denominated 10x band); tail-100 reads stand at
  3–7 ms at every plateau; the chain verifies at every plateau;
  and the journal survived its writer being killed mid-append at
  94,057 events with its chain intact and nothing lost. The
  absolute append latencies are fsync-bound and host-variable —
  this run's disk charged tens of milliseconds per commit where
  the first act's table above caught a fair-disk day (0.061 ms);
  both are this VM, and at house volume (hundreds of events a
  day) either is orders of magnitude inside the need. What the
  settlement turns on is the curve, and the curve is flat.
- **JSONL's rejection confirms, harder.** Its append re-reads
  and re-parses the whole file per append: block p50 rose from
  44.7 ms (events 0-5,000) to 135.2 ms (events 5,000-9,500) and
  was still climbing when the denominated 900 s wall cap stopped
  the run at 9,500 appends, short of its 30,000 target. Its
  reads at small scale are genuinely good; the append curve is
  the store question, and it decides.
- **One defect stands against the store (GR #983).** The hash
  chain is single-instance: `append` chains over the journal
  instance's own last-chain snapshot, so two *processes*
  appending to one journal file interleave rows whose links do
  not chain, and `verify()` reports the intact history as
  altered — while inserts and dedupe across the processes are
  exactly right (the engine does serialize the writes; it does
  not serialize the chain). The first act's cross-process
  sentence is corrected by this record. The deployment rule
  until the cure lands: **one writer process per journal** —
  which is the publish endpoint's shape as built, and in that
  shape the chain holds, as every plateau above shows.
- **The authentication confirms as built and as attacked.**
  Every denominated attack case landed on its expected outcome:
  no token, a wrong token, a revoked token (revocation takes
  effect on endpoint reload — the endpoint loads its token
  store once at startup), an ingress-spoof attempt (the stored
  event carries the token's agent, never the claimed name), a
  malformed event, and the webhook door without / with a wrong /
  with a correct HMAC signature; duplicate publishes resolve
  idempotently; the token file at rest holds hashes only, mode
  0600.
- **Live reads (the Author's requirement, 2026-12-17; the demo
  page's contract, GR #962).** The store serves live reads:
  measured through a prototype serving read bound to the demo
  page's contract — a public `GET` returning the
  `signaling-journal/1` feed shape with `served_at` stamped at
  serve time, CORS-open to the Pages origin, read from the same
  journal the endpoint writes — publish-to-visible latency over
  50 trials stood at p50 0.194 s / p95 0.383 s against a
  denominated 10 s bar, and a 24 h serve window (301 events,
  ~188 KB at house rate) built in ~190 ms by the tail-window
  read at a year's volume. The endpoint as built does not yet
  expose that route (its `/tail` is the router's token-gated
  pull in a different shape): **the serving route is the
  settlement's named remainder**, its shape denominated by
  #962's contract, its serve window denominated at 24 h and its
  read shape as the tail-window build by this measurement. The
  literal serving URL is deployment setup (the Funnel route),
  shadow-run work.

## The GPU queue adapter (Beat 2, tranche 2)

`gameright.signal.queue_adapter` is the journal's intake from the
GPU host's queue: one read of the queue folders and the feeder
registry (the same records `gpu-queue.py status` / `staged` read),
diffed against the last good read into envelope events —
`gpu.job_queued`, `gpu.job_started`, `gpu.job_finished`,
`gpu.job_failed`, `gpu.job_repeating`, and the two tenant
conditions the two-pool rule turns on: `gpu.tenant_idle` and
`gpu.tenant_verification_only` (the tenant busy only with
background verification while productive work waits — busyness is
never reported as productive use). Terminal events name the next
job the feeder will dispatch, so a finished signal carries its
successor with it.

The denominations the build had to make stand in the module
docstring, flagged on #952: baseline-then-diff (the first whole
read primes silently); the catch-up chain for movement inside a
poll gap; an unreadable queue is UNKNOWN, never idle, and a
partially unreadable queue freezes the unread section rather than
emptying it; and the productive/verification class is a derived
purpose axis (an explicit `job_class` field wins, a `dd` smoke run
is verification, an issue-linked job is productive, anything else
is unclassified) — the queue record carries no purpose field
today, and the lane axis DepthDriver stamps on its jobs
(`class_effective`) is a different axis and is not read as one.
The adapter is read-only: it never submits, unstages, or touches
the queue, the one-job-at-a-time rule, or the shared checkout.
`DictQueueSource` is the fixture form of the same read, for the
scripted movement suite (§9 items 3 and 8).
