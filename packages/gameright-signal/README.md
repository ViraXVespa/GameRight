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

## Setup

The system stands up from this package's own routes alone — no
house knowledge, no chat context. (`gameright signal setup` with
no arguments prints these same steps.)

**Install.** Python 3.12+. Install the core and this module (the
console script is `gameright`; the core never depends on this
module, so leave it out and there is simply no `signal` group):

```
pip install gameright-core gameright-signal   # or, from a checkout:
pip install ./packages/gameright-core ./packages/gameright-signal
```

**1. Lay down a deployment.**

```
gameright signal setup --root <deployment-dir> \
    --repos owner/repo[,owner/repo...] [--agents orchestrator,worker-a] [--port 8790] \
    [--tz America/Chicago] [--flag-receiver <desk>]
```

This writes the journal (`journal.db`, SQLite), the token file
(`tokens.json`, hashes only, mode 0600), the command inbox and
`deployment.json` (repos watched, endpoint host/port, webhook
secret); prints each agent's publish token **once** — store each
where its agent reads it — and proves the stand-up against itself:
a `deployment.started` event appended, read back, chain verified.
`deployment.json` also carries the deployment's own declarations:
`display_tz` (the timezone signal times render in — UTC until a
deployment declares its own) and `flag_receiver` (the desk flag
signals route to, named by its role until the deployment names
its holder).

**2. Serve the endpoint.**

```
gameright signal serve --deployment <deployment-dir>
```

It runs in the foreground (background it with your service
manager or shell job control, and stop it by ending the process).
Host and port come from `deployment.json`. Check it is up:
`GET /health` → `{"events": N, "chain_ok": true}` (no token
needed).

**3. Publish movement.** From the CLI, which builds the full
envelope for you:

```
gameright signal publish <type> --summary "..." \
    --url http://<host>:<port> --token <this agent's token> \
    [--repo owner/repo] [--refs k=v ...]
```

Or raw HTTP: `POST /events` with `Authorization: Bearer <token>`
and a JSON body carrying at least `{"type": ..., "source_key":
...}`. `source_key` is the event's dedupe identity (the dedupe
key is `type|source_key`) — one stable key per source record.
Optional fields: `occurred_at` (epoch seconds; default: server
time), `provenance` (default: `reported`), `summary`, `repo`,
`refs`, `source_hash`. The server stamps `ingress` from the
token; a publisher cannot claim another agent's name.

**4. Read the journal back.** CLI: `gameright signal tail
--deployment <deployment-dir>`. HTTP (what live pages fetch):
`GET /tail?from=<seq>` with any valid token; the reply carries
the events plus the journal's latest seq, so a reader polls
incrementally. Issue a read-only page its own token:
`gameright signal token issue --deployment <deployment-dir>
--agent <name>` (also `list` / `revoke`).

**5. Webhooks — only for live GitHub intake.** Register a webhook
on each watched repo: payload URL = your endpoint's
`/webhooks/github`, secret = the deployment's `webhook_secret`
(printed at setup), content type `application/json`, events:
`issues`, `issue_comment`, `pull_request`,
`pull_request_review_comment`, `check_run`. A local publish/read
proof needs no webhook; polling (`signal serve` deployments add
the GitHub adapter's poll) is the reconciliation fallback.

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
faster. Cross-process safety under concurrent ingress comes from
the engine's write serialization rather than file-lock choreography.
JSONL remains the journal's export and interchange form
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

**Live reads (the settlement's third leg — the Author's
requirement on #952, 2026-12-17): the store serves live reads to
the demo surface.** The same endpoint process serves
`GET /tail?from=N` straight from the SQLite store the webhook
intake appends to: a page fetches the journal at view time, the
response carries the journal's head seq (`latest`) so the page
polls incrementally from its cursor, and freshness is the
intake's own — webhook deliveries land at movement time, so the
read is seconds-fresh by construction, never an export on a
cadence. (This is also why the store had to be SQLite: a store
whose reads contend with an append path that re-reads the file
cannot serve view-time reads at this freshness.) The read is
authenticated by the same per-agent tokens — a deployment
issues the page a read-only token like any agent's
(`gameright signal token issue --deployment <dir> --agent
<name>`) — and the read routes carry
open CORS: the envelope carries only public-record movement,
so the token gates abuse, not secrecy. `GET /health` (journal
count, chain state) is unauthenticated, for liveness checks.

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
