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

- **The event journal's remains** (`gameright.signal.journal`) —
  the reference classifier alone: the append-only stores stand
  archived, their opens and the journal read path retired
  (GR #2212); the domain layer is the system's store. The
  §3.6 envelope stands in `gameright.signal.envelope`.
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
- **Setup** (`gameright signal setup`, and the Setup section below)
  — the shipped setup surface: the system stands up from this
  package's own routes alone.

## Setup

Two generations stand on this surface. The signal system a new
setup stands up is the domain system, the current generation:
`gameright signal setup --domain-init`, on the deployment's
Postgres database (`--journal-backend postgres` with its DSN;
setup refuses the declaration otherwise), then the operator's
`gameright signal populate --deployment <deployment-dir>` for
the initialization, then `signal serve`, which runs the domain
serve. The steps below, and the printed steps they repeat, are
the journal form — the prior generation, standing whole for the
deployments that have not cut over. (The journal form's read
path is retired, GR #2212: no command reads a journal, and the
steps below stand as that generation's record.)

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
    --repos owner/repo[,owner/repo...] [--agents NAME] [--port 8790] \
    [--tz America/Chicago] [--flag-receiver <desk>]
```

This writes the journal (`journal.db`, SQLite — or Postgres,
where `--journal-backend postgres` declares it; see the Postgres
backend section below), the command inbox and
`deployment.json` (repos watched, endpoint host/port, webhook
secret), and proves the stand-up against itself:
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
`GET /health` → `{"events": N, "chain_ok": true,
"chain_verified_through": N, "chain_verified_at": <epoch>,
"chain_first_bad_seq": null}` (no credential needed). The chain's
standing is the incremental frontier's (GR #1346): the answer
states how far the audit has re-verified, and a store that
cannot answer its count answers 503 instead.

**3. Set a surface up and publish movement.** Configure the
one `gameright-signal` GitHub App on the host and sign the
surface in on its machine. Enrolment completes at the
surface's first verified presentation — the serve stores the
verifier hash (or, on the cloud-oidc leg, the token's claims)
from the presentation itself, and no host act follows:

```
gameright signal surface app --deployment <deployment-dir> \
    --client-id <id> --owner <GitHub login>
gameright signal surface-setup --surface <surface> \
    --serve-url http://<host>:<port> --client-id <id>
```

Then publish from the CLI, which builds the full envelope for you:

```
gameright signal publish <type> --summary "..." \
    --surface <surface> [--repo owner/repo] [--refs k=v ...]
```

Or raw HTTP: `POST /events` with `Authorization: Bearer <credential>`,
`X-GameRight-Surface: <surface>`, `X-GameRight-Verifier: <verifier>` and a JSON body carrying at least `{"type": ..., "source_key":
...}`. `source_key` is the event's dedupe identity (the dedupe
key is `type|source_key`) — one stable key per source record.
Optional fields: `occurred_at` (epoch seconds; default: server
time), `provenance` (default: `reported`), `summary`, `repo`,
`refs`, `source_hash`. The server stamps `ingress` from the
verified surface.

**4. Read it back.** The domain serve's state answer:
`GET /state?initial=1` on the deployment's endpoint — the
record the page reads, seen whole. (The journal form's read
command stood here in that generation; the journal read path
is retired, GR #2212.) `gameright signal surface list` and
`revoke` manage the enrolled surfaces.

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
faster. JSONL remains the journal's export and interchange form
(the tail command that read either store is retired with the
journal read path, GR #2212; the JSONL store class shipped for
deployments that wanted a text file and accepted its append
curve).

**Publish-endpoint authentication: one GitHub App and a
verifier per surface (GR #2322).** The `gameright-signal` App
attests the owner. Each surface's identity is its row in the
layer's `surfaces` table, and a per-surface verifier, held on
the surface's host and enrolled as a hash at its first
verified presentation, proves which surface is calling. Grok Build uses its platform's OIDC identity token.
The serve stamps the event's `ingress` from the verified
surface. The scheme is transport-agnostic: the house deployment
reaches the endpoint through a Tailscale Funnel. See
`design/signal-surface-auth.md`.

**Confirming measurement (GR #969, Tranche 3)** — the settlement
re-measured with the adapters' real event shapes (envelopes of
471–728 canonical bytes, derived by the GitHub deriver, the queue
differ, and the runtime adapter) at plateaus of 5,000 / 30,000 /
100,000 events (300/day stated), on the house VM (harness:
`tests/measure_s13_settlement.py`; full record on #969 and the
settlement record on #952):
- **The store confirms.** SQLite's append stays flat in the
  journal's size (p95 50.1 ms at 5,000 events, 88.9 ms at 100,000 —
  inside the stated 10x band); tail-100 reads stand at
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
  was still climbing when the stated 900 s wall cap stopped
  the run at 9,500 appends, short of its 30,000 target. Its
  reads at small scale are genuinely good; the append curve is
  the store question, and it decides.
- **One defect stood against the store (GR #983) — found by
  this measurement, cured in the serving route's landing.** The
  hash chain was single-instance: `append` chained over the
  journal instance's own last-chain snapshot, so two *processes*
  appending to one journal file interleaved rows whose links did
  not chain, and `verify()` reported the intact history as
  altered — while inserts and dedupe across the processes were
  exactly right (the engine does serialize the writes; it did
  not serialize the chain). The first act's cross-process
  sentence is corrected by this record. The interim rule —
  **one writer process per journal**, the publish endpoint's
  shape as built, in which the chain held at every plateau —
  stood until the cure landed with the serving route (PR #987):
  `append` now re-reads the chain head inside an IMMEDIATE
  write transaction, and both stores carry the interleave
  witness.
- **The authentication confirmed as built and as attacked**
  (the retired bearer scheme, replaced by GR #2322).
  Every stated attack case landed on its expected outcome:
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
  stated 10 s bar, and a 24 h serve window (301 events,
  ~188 KB at house rate) built in ~190 ms by the tail-window
  read at a year's volume. The serving route has since landed
  in the stated shape (GR #986, PR #987): the publish
  endpoint serves a public `GET /feed` answering the #962
  contract — the feed envelope with `served_at` stamped at
  serve time and the last 24 hours of events in occurred_at
  order, CORS naming the demo's origin — from the journal's
  tail-window read, beside its token-gated `GET /tail` pull
  and the unauthenticated `GET /health`. The literal serving
  URL is deployment setup (the Funnel route), shadow-run work.

## The Postgres backend (GR #1091): the store as a setup choice

The settlement above stands: **SQLite is the journal's default
store**, and a deployment that declares nothing else has exactly
the journal it has today. Postgres is the optional setup for a
host that already runs it — the Author's direction (2026-12-17):
"we can make the postgres an optional setup and leave our SQLite
implementation as an option."

**The naming is the journal reference itself.** Wherever a
deployment names its journal — `deployment.json`'s `journal`
entry, or `--journal` — a filesystem path names the file stores
(SQLite by suffix, JSONL otherwise) and a Postgres DSN — a
`postgres://` URI, or a keyword conninfo (`host=… dbname=…`) —
names the Postgres store (`gameright.signal.journal_postgres`).
Setup names it directly:

```
gameright signal setup --root <dir> --journal-backend postgres \
    --journal-dsn postgres://user:pass@host:5432/dbname
```

The DSN may instead come from the `GAMERIGHT_DOMAIN_DSN`
environment variable, so it need not ride a command line. It is
written to `deployment.json` — the deployment's own private
configuration, where its webhook secret already stands — under
the key of the layer it homes: `journal` for a journal
deployment, `domain` for a deployment declaring the domain
layer (GR #1837). It is never printed: setup's output shows
the DSN with its password masked. The driver is psycopg 3, an optional extra
(`pip install 'gameright-signal[postgres]'`); the package imports
and runs without it, and opening a DSN without the driver names
the cure.

**The backend's reason is push.** A Postgres append issues a
`NOTIFY` on the journal's channel (`gameright_journal`) inside
the append transaction, so listeners wake exactly when the row
commits — never before. The payload is a compact JSON object
naming the appended row: `{"seq", "event_id", "type"}`. A
consumer subscribes with the store's `subscribe()` and reads
from the seq it holds, instead of polling. Under SQLite nothing
changes: the tailer, the pollers, and the page's feed reads poll
as they stand, and the sustained-condition signals keep their
durations under either backend — those holds are policy, not
detection delay.

**One contract, two proofs.** The Postgres store implements the
journal interface whole — append-only, append idempotent on the
dedupe key, the same chain hash over the same canonical
envelopes, so a history verifies identically under either
backend. The #983 discipline carries over in Postgres form: the
dedupe check, the chain head's re-read and the insert run in one
transaction, appends serialized across processes by a
transaction-scoped advisory lock. The contract specimens
(`tests/test_journal_postgres_1.py` and its sibling files) run against a real server
wherever `GAMERIGHT_TEST_POSTGRES_DSN` names one the run may
create a scratch database on — append/read/tail/count, dedupe,
tamper evidence, chain parity with SQLite over the same history,
concurrent instances, and the NOTIFY proof (an append notifies;
a duplicate does not). **Board CI carries no Postgres today**, so
there the specimens skip with the reason named; the standing
witness is the proof run against the deployment host's own
PostgreSQL 15, recorded on #1091.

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

The stated forms the build had to make stand in the module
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
