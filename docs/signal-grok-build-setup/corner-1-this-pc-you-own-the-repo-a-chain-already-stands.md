## Corner 1 — this PC, you own the repo, a chain already stands

The deployment directory already exists (the guided
default is `~/signal-deployment`). Do not run `signal
setup` again. A second setup over a standing chain
refuses. If the chain stands in another directory, use
that directory in the commands below.

Use the publish token that deployment already accepts.
Do not issue a new agent name for this desk. The serve
reads its token table when it starts, so a name issued
after that start is refused until the process loads the
table again. Read the existing token from the file the
host already keeps beside the deployment, and pass that
value. It stays out of the repo, out of
`.grok/config.toml`, and out of chat.

GitHub reads outward stay this machine's one `gh` login,
shared by every surface on the host. Verify with
`gameright signal gh-access`, as
[signal-setup-guide.md](../signal-setup-guide.md) step 3
already states. That credential is not a per-surface
token, and the publish door does not consult it. A
fine-grained token is the form that login takes on a
host that should not hold the full login. It is still
one credential for the host.

Confirm the serve is up (`gameright signal serve` if it
is not), then publish the proof pair. Read the token from
the file at the moment of publish. The angle brackets are
the file's value, not text you commit:

```console
$ gameright signal publish worker.started \
    --summary "Grok Build enrolls on the standing chain" \
    --line "Grok Build enrolls on the standing chain" \
    --desk "Grok Build" --worker grok-build-enroll \
    --source-key grok-build:enroll:started \
    --url http://127.0.0.1:8790 --token <the deployment's publish token>
$ gameright signal publish worker.finished \
    --summary "Grok Build stands on the chain" \
    --line "Grok Build stands on the chain" \
    --desk "Grok Build" --worker grok-build-enroll \
    --source-key grok-build:enroll:finished \
    --url http://127.0.0.1:8790 --token <the deployment's publish token>
```

Verify, all of these:

- The token list is unchanged. This desk added no agent
  name.
- `deployment.json` has no new entry under
  `ingress_modes`.
- `~/.grok/sessions` is a directory.
- Each publish answers. A journal serve names a `seq`,
  the started's lower than the finished's. A domain
  serve names the writes it performed and any unmapped
  type. That answer is the proof the publish landed.
- The serve's state answer (`curl
  "http://127.0.0.1:8790/state?initial=1"`) shows the pair.
  The ingress is the token's agent name. The summary is
  this desk's line. (The journal read path that once
  carried this read is retired, GR #2212; the domain
  serve's state is the read-back.)
- `http://127.0.0.1:8790/` names the desk Grok Build and
  the worker `grok-build-enroll`, in the lines just sent.
  A chain you cannot read back is not enrolled.
