## The emit form — publish, never emit

Your door is **`signal publish` / `POST /events`**, the
outside form. The other form, `signal emit`, is a
deployment-local wrapper that appends to a file on the
deployment's own disk — it cannot reach the layer from
your machine, and it is not yours.

### With the CLI

```console
$ gameright signal publish worker.started \
    --summary "Taking up the platform tests" \
    --line "Grok Build takes up the platform tests" \
    --worker build-2291 \
    --issue-ref GameRight#2291 \
    --source-key build:2291:started \
    --surface <your key>

$ gameright signal publish worker.finished \
    --summary "Tests complete — PR #NNNN merged, checks green" \
    --line "Grok Build finished the platform tests" \
    --worker build-2291 \
    --issue-ref GameRight#2291 \
    --source-key build:2291:finished \
    --surface <your key>
```

The CLI builds the full envelope for you, and signs
with your surface configuration: a fresh identity
token is minted for the call, and nothing of yours
is stored between calls. The fields that matter:

- **type** — `worker.started` / `worker.finished` for
  lifecycle; other movement takes its own type from
  the contract's registry (signal.md).
- **--line** — your own viewer line: plain language
  for an outside viewer, **at most 15 words**, written
  by you at the moment of movement. Over the limit
  the publish is refused, never trimmed — shorten it
  and send again.
- **--surface** — your surface configuration. It
  supplies the endpoint and your credential form.
  The serve takes your desk from your row in the
  layer.
- **--worker** — the worker id, stable across the pair.
- **--issue-ref** — the work's reference, `Owner/Repo#NNN`.
- **--source-key** — the event's dedupe identity: the
  layer dedupes on `type|source_key`, so one stable
  key per source record makes a re-sent publish a
  no-op instead of a duplicate. The form above —
  `build:<work>:<act>` — is this walk's; any stable,
  unique-per-record key serves.

### With raw HTTP

```console
$ curl -X POST <endpoint>/events \
    -H "Authorization: Bearer <token>" \
    -H "X-GameRight-Surface: <your key>" \
    -H "Content-Type: application/json" \
    -d '{"type": "worker.started",
         "source_key": "build:2291:started",
         "summary": "Taking up the platform tests",
         "line": "Grok Build takes up the platform tests",
         "sub_contact": "Grok Build",
         "worker": "build-2291",
         "refs": {"issue_ref": "GameRight#2291"}}'
```

`<token>` is minted at the moment of the call:
`python -m gameright.core.surfacecredential <your key>`
prints it in the `Authorization` header, beside your
surface header — the only two headers your form
carries. The body requires at least `type` and
`source_key`. Optional: `occurred_at` (epoch seconds;
default the server's clock), `provenance` (default
`reported`), `summary`, `repo`, `refs`, `source_hash`,
and the envelope's carried fields (`sub_contact`,
`worker`, `line`, `label`, `phase`, `door`). The
answer names the writes the publish performed in the
layer; a type with no domain home is named in the
answer as unmapped, not silently dropped.
