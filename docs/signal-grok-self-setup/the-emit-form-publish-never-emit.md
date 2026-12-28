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
    --line "Grok Bot takes up the live trial" \
    --worker grok-1390 \
    --issue-ref GameRight#1390 \
    --source-key grok:1390:started \
    --surface grok-bot

$ gameright signal publish worker.finished \
    --summary "Trial complete — PR #NNNN merged, checks green" \
    --line "Grok Bot finished the live trial" \
    --worker grok-1390 \
    --issue-ref GameRight#1390 \
    --source-key grok:1390:finished \
    --surface grok-bot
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
- **--surface** — your surface configuration. It supplies
  the endpoint and your credential. The serve takes your
  desk, `Grok Bot`, from your row in the layer.
- **--worker** — the worker id, stable across the pair.
- **--issue-ref** — the work's reference, `Owner/Repo#NNN`.
- **--source-key** — the event's dedupe identity: the
  journal dedupes on `type|source_key`, so one stable
  key per source record makes a re-sent publish a
  no-op instead of a duplicate. The form above —
  `grok:<work>:<act>` — is the house's; any stable,
  unique-per-record key serves.

### With raw HTTP

```console
$ curl -X POST <endpoint>/events \
    -H "Authorization: Bearer <credential>" \
    -H "X-GameRight-Surface: grok-bot" \
    -H "X-GameRight-Verifier: <verifier>" \
    -H "Content-Type: application/json" \
    -d '{"type": "worker.started",
         "source_key": "grok:1390:started",
         "summary": "Taking up the Grok ingress live trial",
         "line": "Grok Bot takes up the live trial",
         "sub_contact": "Grok Bot",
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
