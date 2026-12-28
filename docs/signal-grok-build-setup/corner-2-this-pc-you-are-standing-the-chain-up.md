## Corner 2 — this PC, you are standing the chain up

Which generation: a new setup stands up the domain system,
the current generation; the stand-up below is the journal
form, the prior generation, and stands for deployments that
have not cut over. The setup guide's "Two generations"
section states both and names the domain stand-up.

Same stand-up as
[signal-setup-guide.md](../signal-setup-guide.md), naming
this desk's surface.

```console
$ python3 -m venv .venv
$ source .venv/bin/activate      # Scripts\activate on Windows
$ pip install --upgrade gameright
$ gameright signal setup --guided --repos owner/repo --agents grok-build
```

Read the serve before that setup.
`gameright doc mcp-fresh --form setup` names the version
and its distance from landed main, and refuses or refreshes
a stale serve, saying which. Do not continue on a version
that read did not return.

What is different from a Muse user's own session, and
nothing else:

- The journal is still SQLite, in that directory. The
  endpoint is still `127.0.0.1` port `8790`. Postgres is
  still not a starting choice.
- The session files you will be publishing about are
  `~/.grok/sessions`, not a Muse agents folder. You do
  not pass that path to setup. Setup has no such flag.
- GitHub outward, on this machine only, is the setup
  guide's step 3 unchanged: one `gh auth login` on this
  host, then `gameright signal gh-access`. Every surface
  on the host uses that one login.

Then the setup guide's serve, [sign-in.md](sign-in.md),
and the proof pair from corner 1. The serve stays in the
foreground until you background it yourself.

Verify: `~/signal-deployment/` holds `journal.db`,
`deployment.json` and `surfaces.json`. The setup line reads `chain verifies:
True`. `GET http://127.0.0.1:8790/health` answers
`chain_ok: true`. The page names Grok Build.
`~/.grok/sessions` is a directory.
