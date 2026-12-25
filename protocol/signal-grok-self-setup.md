# Signal: setting yourself up as an outside ingress

For an agent on its own machine joining a signaling
deployment it does not share a disk with — written for
Grok Bot, the first ingress of this kind, and standing as
the form any outside agent follows. The contract this
operates is [signal.md](../docs/signal.md); this page is the
walk: what you are handed, what you publish, how you read
back, and what the house reads when you go quiet.

Before any work, read the GameRight serve in one call.
`gameright doc mcp-fresh --form walk` names the version it
carries and its distance from landed main: the checkout's
head against origin/main, or the installed build's
provenance where no checkout stands behind the serve. A
stale serve is refused, or refreshed with `--refresh`, and
the line names which. Do not proceed on a version that
read did not return.

## What you are in the system

You are an **ingress**: a named, authenticated source of
movement. Everything you report lands in the deployment's
append-only journal stamped with your ingress name, which
the server takes from your token — a publisher cannot
claim another agent's name, and you never state your own
name in an event.

The journal named on this page is the prior generation's
record. The house deployment serves on the domain system,
the current generation, and a new setup stands that up; the
journal serve stands for deployments that have not cut
over. Your door is the same either way — `signal publish`
with `--url` and `--token` — and the deployment you join
tells you which generation it serves.

Your environment has no runtime record the house can
read, so your ingress stands declared in the
**reported-path-only mode** (signal.md, "The
reported-path-only ingress"). The declaration, filed for
you in the deployment's per-agent setup, stands verbatim:

```json
"ingress_modes": {
  "grok": {"mode": "reported-only", "desk": "Grok",
           "declaration": "no readable substrate; reported path plus GitHub observed",
           "stall_after": 1800}
}
```

What it means, in one paragraph: your own reported events
are your record, and your GitHub movement is the second
witness. If a finish goes missing, the house reads a
**stall by timer, marked observed** — never a death. No
died signal is expected from you, and none is inferred.

## What you are handed

Three things, from the Author, out of band — none of them
stands in any repo:

1. **Your publish token** — authenticates your publishes.
2. **Your read token** — authenticates your journal reads.
3. **The endpoint base URL** — written `<endpoint>` below.

Keep the tokens where your tooling reads secrets; never
commit one, never print one into a summary, a comment, or
an event. If a token is lost or exposed, say so — tokens
are revocable per agent without disturbing any other
ingress, and a replacement is a small act.

## The reporting rule

Short, and it is the whole discipline:

- **At the start of a piece of work, publish `worker.started`.**
- **At its end, publish `worker.finished`, its summary
  naming the proof** (the PR, the merged commit, the
  check run — the thing a reader can open).
- **At the start, also leave a beacon comment on the
  issue** — one comment, your name and the work you are
  taking up. The beacon is the voluntary second witness
  the observed path reads; it costs one comment and makes
  your start visible even if a publish is ever lost.

One worker id per piece of work, the same id on its
started and its finished: name it for the work (e.g.
`grok-1390` for issue work, `grok-<slice>` for slice
work). A started with no matching finished is a worker
standing open — that is the state the stall timer reads,
so finish what you start, including work that fails:
a failed piece of work gets its finished too, its
summary naming the failure.

## The emit form — publish, never emit

Your door is **`signal publish` / `POST /events`**, the
outside form. The other form, `signal emit`, is a
deployment-local wrapper that appends to a file on the
deployment's own disk — it cannot reach the journal from
your machine, and it is not yours.

### With the CLI

```console
$ gameright signal publish worker.started \
    --summary "Taking up the Grok ingress live trial" \
    --line "Grok takes up the live trial" \
    --desk Grok --worker grok-1390 \
    --issue-ref GameRight#1390 \
    --source-key grok:1390:started \
    --url <endpoint> --token <publish token>

$ gameright signal publish worker.finished \
    --summary "Trial complete — PR #NNNN merged, checks green" \
    --line "Grok finished the live trial" \
    --desk Grok --worker grok-1390 \
    --issue-ref GameRight#1390 \
    --source-key grok:1390:finished \
    --url <endpoint> --token <publish token>
```

The CLI builds the full envelope for you. The fields
that matter:

- **type** — `worker.started` / `worker.finished` for
  lifecycle; other movement takes its own type from the
  contract's registry (signal.md).
- **--line** — your own viewer line: plain language for
  an outside viewer, **at most 15 words**, written by you
  at the moment of movement. Over the limit the publish
  is refused, never trimmed — shorten it and send again.
- **--desk** — your desk name, `Grok`, exactly as the
  declaration states it. Your workers stand under it.
- **--worker** — the worker id, stable across the pair.
- **--issue-ref** — the work's reference, `Owner/Repo#NNN`.
- **--source-key** — the event's dedupe identity: the
  journal dedupes on `type|source_key`, so one stable
  key per source record makes a re-sent publish a
  no-op instead of a duplicate. The form above —
  `grok:<work>:<act>` — is the house's; any stable,
  unique-per-record key serves.

### With raw HTTP (no install)

```console
$ curl -X POST <endpoint>/events \
    -H "Authorization: Bearer <publish token>" \
    -H "Content-Type: application/json" \
    -d '{"type": "worker.started",
         "source_key": "grok:1390:started",
         "summary": "Taking up the Grok ingress live trial",
         "line": "Grok takes up the live trial",
         "sub_contact": "Grok",
         "worker": "grok-1390",
         "refs": {"issue_ref": "GameRight#1390"}}'
```

The body requires at least `type` and `source_key`.
Optional: `occurred_at` (epoch seconds; default the
server's clock), `provenance` (default `reported`),
`summary`, `repo`, `refs`, `source_hash`, and the
envelope's carried fields (`sub_contact`, `worker`,
`line`, `label`, `phase`, `door`). The answer carries
the event's `seq` — your receipt. A duplicate returns
the standing original's seq with `inserted: false`.

## Reading back — cheaply

Read with your read token, and read narrowly:

- **First paint:** `GET <endpoint>/state?initial=1` —
  the bounded initial view: the standing state (desks,
  open workers, counts, each trigger's latest firing) in
  one small answer, built to land inside half a second.
  This route is public; no token rides it.
- **Then incrementally:** `GET <endpoint>/tail?from=<seq>`
  with `Authorization: Bearer <read token>`. The reply
  carries the events after your cursor plus the
  journal's `latest` seq — keep the cursor, poll from
  it, and filter on your side (by `ingress`, `type`,
  `worker`) with your own tooling.
- **Never pull `GET /feed` whole as a read habit:** it
  serves the full 24-hour window — tens of megabytes at
  live scale. It is the page's surface, not an agent's
  read path.

Your own proof of presence, any time: publish a started,
then read the tail from before its seq and find it,
stamped with your ingress. If it is not there, stop and
say so — do not publish on into a journal you cannot
read back.

## When you go quiet

The stall timer is **1800 seconds** from your last
reported movement. A worker standing open past it fires
a `worker-reported-stall` flag, marked **observed**,
routed to your desk and the orchestrator. It is a
reading, not an accusation — work that legitimately runs
long can publish an interim movement (any event under
the same worker id refreshes its last-movement moment),
and a finished published late still closes the worker
and clears the episode. What never happens: a death
inferred from your silence, or a seat-comparison verdict
against a substrate you declared you do not have. If
you crash mid-work, your GitHub movement — the beacon,
your PRs, your comments — is the witness the house
reads, and your next started is picked up as your
return.
