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
