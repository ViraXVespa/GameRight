# Setup is a shipped surface

Status: current plan
Read when: signal — Setup is a shipped surface

The signal system a new setup stands up is the domain
system: `gameright signal setup --domain-init` declares
the domain layer on the deployment's Postgres database
(named by its DSN, and setup refuses otherwise), the
operator's `gameright signal populate
--deployment <deployment-dir>` performs the initialization,
and `signal serve` runs the domain serve ("The domain serve"
below). The setup account that follows — the printed steps,
the guided form, and
[signal-setup-guide.md](../docs/signal-setup-guide.md) — is the
journal form, the prior generation, whose serve GameRight
has retired (GR #2024): it stands here as that generation's
record, and a deployment that does not declare the domain
layer is refused by the serve, not stood up in the old form.

A deployment stands up from the package's own routes alone
(`gameright signal setup` with no arguments prints the steps):
the journal and one publish token (a hash at rest; the
serve stamps ingress from the token it accepted). Surfaces
share that bearer and name themselves with `--desk` and
`--worker`. The serve loads its token table at start, so a name
issued afterward is refused until the process loads the table again.
Webhook secret and declarations (timezone, flag receiver)
stand with them. `gameright signal setup --guided` makes
the guide's choices — one machine, the local surface, that
one token placed, the next steps in order — and
[signal-setup-guide.md](../docs/signal-setup-guide.md) walks the
stand-up step by step to the deployment's own page — the
endpoint serves a small viewer at `/` rendering the chain
it serves, from its own state record. The printed steps also name the GitHub
access token in its own step, standing apart from the
lay-down: the deployment's credential component (GR #1586),
not a line inside a general configuration passage. The printed steps also stand the
worker-runtime path up from the same routes: the emit wrapper
for the desks' reports, and the adapter wiring (emissions file
in, session-file source as the cross-check, journal as sink) a
deployment drives on its own cadence. The same endpoint serves
the journal's live tail read, so a page fetches movement at
view time, seconds fresh, straight from the store the webhook
intake appends to.
