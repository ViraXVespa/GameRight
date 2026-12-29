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
record of *movement events* (facts that something happened, with
source links and timestamps) over the domain layer's current-state
database: the layer's tables hold the standing state, and every
signal that needs current state reads it there. If the layer and
GitHub ever disagree, GitHub wins and the layer's record is
corrected against the source; recorded history is never rewritten.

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
- **The reconciler** (`gameright.signal.reconciler`) — reconciles
  the layer's record against the live sources, records corrections
  for divergence, flags proof-less closures and stale faces,
  verifies aggregate claims against the board, and runs the
  lost-waits census as its standing measurement.
- **Setup** (`gameright signal setup`, and the Setup section below)
  — the shipped setup surface: the system stands up from this
  package's own routes alone.

## Setup

The signal system stands up in its domain form alone:
`gameright signal setup --domain-init`, on the deployment's
Postgres database — named by `--domain-dsn` or the
`GAMERIGHT_DOMAIN_DSN` environment variable (a stand-up that
does not declare the domain layer is refused, GR #2037) — then
the operator's `gameright signal populate --deployment
<deployment-dir>` for the initialization, then `signal serve`,
which runs the domain serve.

The system stands up from this package's own routes alone — no
house knowledge, no chat context. (`gameright signal setup` with
no arguments prints the standing steps; the walk below follows
them.)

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
    [--tz America/Chicago] [--flag-receiver <desk>] \
    --domain-init --domain-dsn postgres://...
```

This writes the command inbox and `deployment.json` (repos
watched, endpoint host/port, webhook secret), and proves the
deployment's database answers before anything is laid down. The
DSN is written to `deployment.json` under `domain`, like the
webhook secret, and never printed (see the domain layer's store,
below). `deployment.json` also carries the deployment's own
declarations: `display_tz` (the timezone signal times render in —
UTC until a deployment declares its own) and `flag_receiver` (the
desk flag signals route to, named by its role until the deployment
names its holder).

**2. Serve the endpoint.**

```
gameright signal serve --deployment <deployment-dir>
```

It runs in the foreground (background it with your service manager
or shell job control, and stop it by ending the process). Host and
port come from `deployment.json`. The serve's data stands by the
setup act's initialization first: `gameright signal populate
--deployment <deployment-dir>`. Check it is up: `GET /health` →
`{"tables_standing": N, "presentation_generation": N}` (no
credential needed).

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
gameright signal publish <type> --summary "..." --worker <id>
```

Or raw HTTP: `POST /events` with `Authorization: Bearer <credential>`,
`X-GameRight-Surface: <surface>`, `X-GameRight-Verifier: <verifier>` and a JSON body carrying at least `{"type": ..., "source_key":
...}`. `source_key` is the event's dedupe identity (the dedupe
key is `type|source_key`) — one stable key per source record.
Optional fields: `occurred_at` (epoch seconds; default: server
time), `provenance` (default: `reported`), `summary`, `repo`,
`refs`, `source_hash`. The server stamps `ingress` from the
verified surface.

An ingress with no readable runtime record — an outside agent on
its own machine — declares the reported-path-only mode in
`deployment.json`'s `ingress_modes`: under it a missing finish
reads as an observed stall at the stall timer, never as a death.

**4. Stand the worker-runtime path up.** Desks sharing a disk
with the deployment report worker movement by appending to the
deployment's emissions file — one record per act, written by the
shipped wrapper:

```
gameright signal emit started --worker <id> --issue <Repo#NNN> \
    --desk <board name> --line "<the worker's own line, at most 15 words>" \
    --deployment <deployment-dir>
gameright signal emit finished --worker <id> --issue <Repo#NNN> \
    --desk <board name> --line "<the worker's own line>" \
    --deployment <deployment-dir>
```

The line is part of the act: refused without one, refused over
the limit, never trimmed. A poller the deployment drives on its
own cadence carries the file into the domain layer through the
runtime adapter, cross-checked by the live session-file source.
An agent on another machine does not use the emit wrapper; its
door is step 3's publish.

**5. Read it back.** The domain serve's state answer:
`GET /state?initial=1` on the deployment's endpoint — the
record the page reads, seen whole; `GET /` on the same endpoint
carries the layer's standing state as the page fetches it. The
journal read-back (`signal tail`) stands retired with the journal
stores (GR #2037): tail refuses a domain deployment in plain
words, and no journal opens from a file reference. `gameright
signal surface list` and `revoke` manage the enrolled surfaces.

**6. Webhooks — only for live GitHub intake.** Register a webhook
on each watched repo: payload URL = your endpoint's
`/webhooks/github`, secret = the deployment's `webhook_secret`
(printed at setup), content type `application/json`, events:
`issues`, `issue_comment`, `pull_request`,
`pull_request_review_comment`, `check_run`,
`issue_dependencies`, `sub_issues`, `push` (push carries the
design documents' currency, GR #1883). A local publish/read
proof needs no webhook; polling (`signal serve` deployments add
the GitHub adapter's poll) is the reconciliation fallback.

**7. Stand the GitHub access token up.** The chain reads out to
GitHub through one access — the deployment's GitHub token, held
on the deployment's host, never carried in a repo, a chat, or a
seat's environment. Its scope is the watched repos; what reads
through it is setup, catch-up after shutdowns, and the hooks'
direct-through-host form. Provision it as the owner's act on the
host (the login the host's `gh` stands under), then verify the
standing:

```
gameright signal gh-access --deployment <deployment-dir>
```

Rotation and revocation are stated acts on the host; after
either, re-run the standing read.

## The domain layer's store: PostgreSQL (GR #1091)

The domain layer's database is PostgreSQL — the one store the
standing form stands on. A deployment names its database — the
domain layer's home — by its Postgres DSN: a `postgres://` URI,
or a keyword conninfo (`host=… dbname=…`). Setup names it
directly:

```
gameright signal setup --root <dir> --domain-init \
    --domain-dsn postgres://user:pass@host:5432/dbname
```

The DSN may instead come from the `GAMERIGHT_DOMAIN_DSN`
environment variable, so it need not ride a command line. It is
written to `deployment.json` — the deployment's own private
configuration, where its webhook secret already stands — under
`domain`, the key of the layer it homes (GR #1837). It is never
printed: setup's output shows the DSN with its password masked.
The driver is psycopg 3, an optional extra
(`pip install 'gameright-signal[postgres]'`); the package imports
and runs without it, and opening a DSN without the driver names
the cure.

**The store's reason is push.** A write to the layer issues a
`NOTIFY` on the layer's channel (`gameright_domain`) inside its
transaction, so listeners wake exactly when the row commits —
never before. The payload is a compact JSON object naming the
written state. A consumer LISTENs on the channel and re-reads
current state when a notice lands: there is no cursor to keep
and no interval to poll on.

The layer's contract specimens run against a real server
wherever `GAMERIGHT_TEST_POSTGRES_DSN` names one the run may
create a scratch database on. Board CI carries no Postgres
today, so there the specimens skip with the reason named.

## Publish-endpoint authentication (GR #2322)

One GitHub App and a verifier per surface. The
`gameright-signal` App attests the owner. Each surface's identity
is its row in the layer's `surfaces` table, and a per-surface
verifier, held on the surface's host and enrolled as a hash at
its first verified presentation, proves which surface is
calling. Grok Build uses its platform's OIDC identity token.
The serve stamps the event's `ingress` from the verified
surface. The scheme is transport-agnostic: the house deployment
reaches the endpoint through a Tailscale Funnel. See
`design/signal-surface-auth.md`.

## The GPU queue adapter (Beat 2, tranche 2)

`gameright.signal.queue_adapter` is the layer's intake from the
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
