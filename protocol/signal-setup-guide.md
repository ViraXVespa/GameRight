# Signal: setting up your own chain — a guided walk

The signal system a new setup stands up is the domain
system, the current generation. This walk stands up the
journal form, the prior generation, for deployments that
have not cut over — see "Two generations" below before
running anything.

For a Muse user standing up the signal system for
themselves, starting from nothing but a Muse install and
a GitHub repo. This page is the walk: each step says what
it does, makes the choice the step contains, gives the
command, and tells you how to verify the stage before the
next one begins. Followed in order, it ends with a running
chain — a deployment serving on your machine, your Muse
enrolled and emitting, its first movement read back from
the journal, and the chain on its page.

The contract the walk stands up is [signal.md](../docs/signal.md) —
that is the reference, and it is written for a reader who
already runs the system. This guide is the path in. The
other walk in this family,
[signal-grok-self-setup.md](signal-grok-self-setup.md),
is for an outside agent joining a deployment that already
exists; here you are creating the deployment.

## Two generations — which one a setup stands up

The signal system comes in two generations, and a setup
must know which one it is standing up.

- **The domain system is the current generation: the
  signal system a new setup stands up.** A deployment
  stands on it when its `signal setup` declares the domain
  layer with `--domain-init`. The domain layer's home is a
  Postgres database, so the declaration needs
  `--journal-backend postgres` and that database's DSN
  (`--journal-dsn`, or the `GAMERIGHT_DOMAIN_DSN`
  environment variable); setup refuses `--domain-init` on
  a deployment whose database is not Postgres. After the
  lay-down, the setup act's initialization is the
  operator's `gameright signal populate --deployment
  <deployment-dir>`, which stands the domain schema up and
  populates each watched repo. `gameright signal serve`
  then runs the domain serve, whose composition opens no
  journal.
- **The journal form is the prior generation.** Its serve
  stands whole as its own composition and its own process
  — the old system's remaining home, in the deployments
  that have not cut over. A deployment laid down without
  `--domain-init` is this generation: SQLite by default,
  or Postgres when declared.

The walk below, from "What you are standing up" to the
end, and the guided form it uses (`--guided`, a
single-machine deployment on SQLite), stand up the
**journal form**. They stand here whole for the uncut
deployments the prior generation serves, and for a reader
joining one. Standing up the signal system anew means the
domain system above.

## What you are standing up

*The prior generation: the journal form, standing for
deployments that have not cut over. A new setup stands up
the domain system ("Two generations" above).*

Three pieces, all on your machine:

- **A journal** — an append-only, hash-chained log your
  Muse reports movement into: work started, work
  finished, each with the worker's own line about it.
- **An endpoint** — a small server that takes those
  reports in, stamps who sent them, and serves the
  journal back.
- **A page** — the endpoint's own page, rendering the
  chain: who is working, on what, and what moved last.

Everything below is one command per piece, in order.

## Step 1 — Install GameRight

The signal system ships inside the `gameright`
metapackage. Install it into a virtual environment that
belongs to the work:

```console
$ python3 -m venv .venv
$ source .venv/bin/activate      # Scripts\activate on Windows
$ pip install --upgrade gameright
```

Verify: `gameright --version` answers, and
`gameright signal setup` on its own prints a list of
steps — that printout is the reference form of everything
this walk does the guided way.

Before the next step, read the serve.
`gameright doc mcp-fresh --form walk` names the version it
carries and its distance from landed main: the checkout's
head against origin/main, or the installed build's
provenance where no checkout stands behind the serve. A
stale serve is refused, or refreshed with `--refresh`, and
the line names which. Do not continue on a version that
read did not return.

## Step 2 — Lay down the deployment

One command, and one fact only you can supply — your
GitHub repo's name, as `owner/repo`:

```console
$ gameright signal setup --guided --repos owner/repo
```

The choices the guided form makes for you, stated:

- **Where:** a directory named `signal-deployment` in
  your home directory (`~/signal-deployment`). Everything
  the deployment is — journal, configuration, tokens —
  lives in that one directory. (`--root` names another.)
- **The journal:** SQLite, a file in the deployment
  directory. That is the starting store and the right one
  for one machine. Postgres exists as the scale path for
  a deployment that outgrows one machine; it is an opt-in
  a standing deployment declares, not a starting choice,
  and nothing in this walk needs it.
- **The endpoint:** `127.0.0.1`, port `8790` — this
  machine only. Reaching the chain from another machine
  is a transport choice you make later, on purpose; the
  reference (signal.md, "Setup is a shipped surface")
  names the shape.
- **Your Muse is enrolled** as the deployment's bearer
  name, `muse`. (`--agents` names one bearer instead.
  More than one name is refused.) Surfaces on this
  deployment share that one publish token and name
  themselves with `--desk` and `--worker`.
- **One token is minted and placed by the act.** The
  deployment's publish token is printed once, stored as
  a hash, and — the guided form's part — placed beside
  the deployment where its readers read it:
  `~/signal-deployment/muse.token`. Treat that file as a
  secret. It is the deployment's credential to publish.

The command proves the stand-up against itself before it
returns: it appends a first event (`deployment.started`),
reads it back, and verifies the journal's chain. Its
output ends with the walk's next steps in order — the
same steps this guide now takes one at a time.

Verify: `~/signal-deployment/` holds `journal.db`,
`deployment.json`, `tokens.json`, and `muse.token`, and
the setup output's self-test line reads
`chain verifies: True`.

## Step 3 — The GitHub access token

One component stands apart from the lay-down, with its
own step: the deployment's **GitHub access token** — the
credential the chain reads GitHub *out* through, for the
reads that are a setup's and a catch-up's business
(deriving board state your local record has not seen).
It is a separate thing from the publish tokens of step 2:
those authenticate agents reporting *in*; this one is the
deployment's own access *out*.

- **Where it lives:** on this machine, in the `gh` CLI's
  authenticated session — the deployment's credential,
  held by the host, never written into the deployment
  directory, a repo, or this guide.
- **Provisioning** is your act on this host, once:
  `gh auth login`, signed in as the account whose repos
  the deployment watches (step 2's repo is the first).
  Its scope is the watched repos: what it may read there
  is what the chain's GitHub reads may read.
- **What reads through it:** the setup-time and catch-up
  derivations, and any hook you later configure to run
  directly through this host. The publish path your Muse
  walks in step 5 does not use it — that is the publish
  token's door.
- **Its failure face:** if the token is absent, expired,
  or scoped under a watched repo, the machinery that
  needs it says so in those words — the access is the
  named problem, never a silent gap in the chain.
- **Rotation and revocation** are the same act reversed:
  `gh auth login` again to rotate, `gh auth logout` to
  revoke — on this host, followed by the same standing
  read to verify the new state.

Verify: `gameright signal gh-access` (the token
component's standing read, GR #1586) names the access's
state — standing, with the watched repos read back — and
names the account, never the token's value.

## Step 4 — Serve the endpoint

```console
$ gameright signal serve --deployment ~/signal-deployment
```

The serve runs in the foreground. Leave it running —
background it with your shell's job control or your
service manager when the walk is done; the deployment is
not up while it is not running.

Verify, from a second shell:

```console
$ curl http://127.0.0.1:8790/health
{"events": 1, "chain_ok": true, ...}
```

`chain_ok: true` is the journal answering whole. (The
one event is step 2's `deployment.started`.)

## Step 5 — Enroll your Muse: its first signal

Your Muse is already enrolled as an agent (step 2);
this step is its first movement, published under its own
name with its own token. Hand your Muse two things: its
token's file (`~/signal-deployment/muse.token` — it reads
the value there; the value never needs to pass through
you), and these commands. At the start of a piece of
work, it publishes a started:

```console
$ gameright signal publish worker.started \
    --summary "Standing up the chain" \
    --line "Standing up my signal chain" \
    --desk muse --worker muse-setup \
    --url http://127.0.0.1:8790 --token <muse's token>
```

and at the work's end, its finished:

```console
$ gameright signal publish worker.finished \
    --summary "The chain stands" \
    --line "My signal chain stands" \
    --desk muse --worker muse-setup \
    --url http://127.0.0.1:8790 --token <muse's token>
```

The form, in one breath: the `--line` is the worker's own
line about the movement, plain language, **at most 15
words** — over the limit the publish is refused, never
trimmed, so shorten it and send again. One worker id
(`muse-setup` here) names one piece of work across its
started and its finished. The server stamps the event's
ingress from the token it accepted. The surface names
itself with `--desk` and `--worker`, not a second token.

Have your Muse publish the pair now, for the work of
standing the chain up — that pair is the enrollment proof
and the walk's first real movement in one.

Verify: each publish answers with the event's `seq` —
two receipts, the started's lower than the finished's.

## Step 6 — Read it back

```console
$ gameright signal tail --deployment ~/signal-deployment
```

You should see three events in order: the deployment's
start, and your Muse's started and finished, stamped
with its ingress. The record the page reads is the same
journal seen whole:

```console
$ curl "http://127.0.0.1:8790/state?initial=1"
```

Verify: the tail shows the pair, and the state answer —
its record stands under the answer's `state` key — counts
all three events in its journal total and carries your
desk, `muse`, with your worker standing in it. If a
publish is not in the journal, stop here: a chain you
cannot read back is not stood up, and the reference's
read forms (signal.md) are where its absence is
diagnosed.

## Step 7 — See it on the page

Open, in a browser on this machine:

```
http://127.0.0.1:8790/
```

That is the deployment's own page, served by the endpoint
itself. It renders this chain and no other: the journal's
standing at the top, your desk with its worker standing
under it, and the latest movement with its lines — the
pair you just published, on the page, in your Muse's own
words. It refreshes itself from the journal as movement
lands.

Verify: the page names your desk and your worker, and
shows the worker's latest line from step 5 in its own
words. The chain is up, and it is yours.

## Optional — the webhook, for live GitHub intake

Nothing above needs GitHub to flow in on its own: your
Muse publishes its movement, and that is a whole chain.
The webhook is the addition that makes the watched
repo's own movement — issues, pull requests, CI — land in
the same journal without anyone publishing it. Register
it when you want that, on each watched repo, as the
repo's owner:

- **Payload URL:** your endpoint's `/webhooks/github`
  path — reachable by GitHub, which for a local endpoint
  means the transport choice of step 2 stands in front
  of it first.
- **Secret:** the deployment's webhook secret — printed
  by step 2's setup, and standing in `deployment.json`
  as `webhook_secret`.
- **Content type:** `application/json`.
- **Events:** issues, issue_comment, pull_request,
  pull_request_review_comment, check_run.

## Keeping it, and where things stand

- The serve is the deployment's life: when it is not
  running, nothing publishes and nothing reads, and the
  journal simply waits — no event is lost by the serve
  being down, because an event exists only once the
  journal has taken it.
- The deployment is a directory of files. Back it up as
  one; restore it as one; a second `gameright signal
  setup` over it refuses rather than layering over a
  standing chain.
- Another surface does not get its own token.
  `gameright signal token issue` refuses: the one publish
  token per deployment. Name the surface with `--desk`
  and `--worker`. An outside agent on its own machine,
  with no session files the house can read, joins by
  the publish door alone — its walk is
  [signal-grok-self-setup.md](signal-grok-self-setup.md).
  A Grok Build desk, sessions on this machine under
  `~/.grok/sessions`, follows
  [signal-grok-build-setup.md](signal-grok-build-setup.md)
  instead.
- The reference for everything this walk stood up —
  the envelope, the event registry, the derivations,
  the runtime path a deployment grows next — is
  [signal.md](../docs/signal.md).
