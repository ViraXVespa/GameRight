## Corner 2 — this PC, you are standing the chain up

Same stand-up as the setup command's own printed steps
(`gameright signal setup` with no arguments prints them),
naming this desk's surface. The shipped surface's account
stands in
[signal-setup-shipped-surface.md](../../design/signal-setup-shipped-surface.md).

Read the serve before that setup.
`gameright doc mcp-fresh --form setup` names the version
and its distance from landed main, and refuses or refreshes
a stale serve, saying which. Do not continue on a version
that read did not return.

The stand-up, in the printed steps' order. First the
package, in the environment of your choice:

```console
$ python3 -m venv .venv
$ source .venv/bin/activate      # Scripts\activate on Windows
$ pip install --upgrade gameright
```

Then the chain itself:

- Declare the domain layer. `gameright signal setup
  --domain-init` declares it on the deployment's Postgres
  database, named by its DSN (`GAMERIGHT_DOMAIN_DSN`).
  Setup refuses a declaration that names anything else —
  the domain layer is the only store a new setup stands
  up.
- Initialize it. `gameright signal populate --deployment
  ~/signal-deployment` performs the initialization.
- Run the domain serve. `gameright signal serve` runs
  it. The serve stays in the foreground until you
  background it yourself.

What is different from a Muse user's own session, and
nothing else:

- The session files you will be publishing about are
  `~/.grok/sessions`, not a Muse agents folder. You do
  not pass that path to setup. Setup has no such flag.
- GitHub outward, on this machine only, is one
  `gh auth login` on this host, then `gameright signal
  gh-access`. Every surface on the host uses that one
  login. The token's placement, scope, and lifecycle
  stand in
  [signal-github-access-token.md](../../design/signal-github-access-token.md).

Then [sign-in.md](sign-in.md), and the proof pair from
corner 1.

Verify: `~/signal-deployment/` holds `deployment.json`.
`GET http://127.0.0.1:8790/health` answers the domain
layer's standing. The endpoint serves its page at
`http://127.0.0.1:8790/`, rendering the chain it serves
from its own state record; once this desk has signed in
and published its pair, the page names Grok CLI.
`~/.grok/sessions` is a directory.
