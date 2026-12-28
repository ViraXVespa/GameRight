## Corner 1 — this PC, you own the repo, a chain already stands

The deployment directory already exists (the guided
default is `~/signal-deployment`). Do not run `signal
setup` again. A second setup over a standing chain
refuses. If the chain stands in another directory, use
that directory in the commands below.

Enrol and sign in this desk as [sign-in.md](sign-in.md)
walks. If `gameright signal surface list --deployment
~/signal-deployment` already names `grok-build`, only the
sign-in on this machine is left.

GitHub reads outward stay this machine's one `gh` login,
shared by every surface on the host. Verify with
`gameright signal gh-access`, as
[signal-setup-guide.md](../signal-setup-guide.md) step 3
already states. That credential is not this desk's
sign-in, and the publish door does not consult it. A
fine-grained token is the form that login takes on a
host that should not hold the full login. It is still
one credential for the host.

Confirm the serve is up (`gameright signal serve` if it
is not), then publish the proof pair. `--surface` takes
the serve URL, the desk and the credential from the
surface configuration:

```console
$ gameright signal publish worker.started \
    --summary "Grok Build enrolls on the standing chain" \
    --line "Grok Build enrolls on the standing chain" \
    --worker grok-build-enroll \
    --source-key grok-build:enroll:started \
    --surface grok-build
$ gameright signal publish worker.finished \
    --summary "Grok Build stands on the chain" \
    --line "Grok Build stands on the chain" \
    --worker grok-build-enroll \
    --source-key grok-build:enroll:finished \
    --surface grok-build
```

Verify, all of these:

- `gameright signal surface list --deployment
  ~/signal-deployment` names `grok-build` with desk
  Grok Build.
- `deployment.json` has no new entry under
  `ingress_modes`.
- `~/.grok/sessions` is a directory.
- Each publish answers. A journal serve names a `seq`,
  the started's lower than the finished's. A domain
  serve names the writes it performed and any unmapped
  type. That answer is the proof the publish landed.
- The serve's state answer (`curl -H @<(python -m
  gameright.core.surfacecredential grok-build)
  "http://127.0.0.1:8790/state?initial=1"`) shows the pair
  under desk Grok Build. The summary is this desk's line. (The journal read path that once
  carried this read is retired, GR #2212; the domain
  serve's state is the read-back.)
- `http://127.0.0.1:8790/` names the desk Grok Build and
  the worker `grok-build-enroll`, in the lines just sent.
  A chain you cannot read back is not enrolled.
