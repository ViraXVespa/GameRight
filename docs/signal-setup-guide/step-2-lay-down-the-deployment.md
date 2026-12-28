## Step 2 — Lay down the deployment

One command, and one fact only you can supply — your
GitHub repo's name, as `owner/repo`:

```console
$ gameright signal setup --guided --repos owner/repo
```

The choices the guided form makes for you, stated:

- **Where:** a directory named `signal-deployment` in
  your home directory (`~/signal-deployment`). Everything
  the deployment is — journal, configuration, surfaces —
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
- **Your Muse is the first surface**, `muse`. (`--agents`
  names others.) Each surface has its own credential;
  step 5 enrols and signs in this one.
- **The surfaces file** `~/signal-deployment/surfaces.json`
  starts empty, mode 0600. It holds each enrolled
  surface's verification settings, so treat it as a
  secret.

The command proves the stand-up against itself before it
returns: it appends a first event (`deployment.started`),
reads it back, and verifies the journal's chain. Its
output ends with the walk's next steps in order — the
same steps this guide now takes one at a time.

Verify: `~/signal-deployment/` holds `journal.db`,
`deployment.json` and `surfaces.json`, and
the setup output's self-test line reads
`chain verifies: True`.
