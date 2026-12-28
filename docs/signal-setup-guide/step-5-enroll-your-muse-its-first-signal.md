## Step 5 — Enroll your Muse: its first signal

The signal system shares one GitHub App,
`gameright-signal`. Print its settings and create it on
GitHub:

```console
$ gameright signal surface app
```

Save the App's client secret to
`~/signal-deployment/gameright-signal.secret` (mode 0600),
configure the App, and sign your Muse in:

```console
$ gameright signal surface app --deployment ~/signal-deployment \
    --client-id <gameright-signal client ID> --owner <your GitHub login>
$ gameright signal surface-setup --surface muse \
    --serve-url http://127.0.0.1:8790 --client-id <gameright-signal client ID>
```

`surface-setup` writes the surface configuration and
prints a device code. Approve it at
https://github.com/login/device. Setup then generates
Muse's verifier and prints its hash. Nothing follows
on the host: enrolment completes at Muse's first
verified presentation — the serve stores that hash when
Muse's first signed publish verifies under it, which
is the pair this step hands it next.

Hand your Muse these
commands. At the start of a piece of work, it publishes a
started:

```console
$ gameright signal publish worker.started \
    --summary "Standing up the chain" \
    --line "Standing up my signal chain" \
    --worker muse-setup \
    --surface muse
```

and at the work's end, its finished:

```console
$ gameright signal publish worker.finished \
    --summary "The chain stands" \
    --line "My signal chain stands" \
    --worker muse-setup \
    --surface muse
```

The form, in one breath: the `--line` is the worker's own
line about the movement, plain language, **at most 15
words** — over the limit the publish is refused, never
trimmed, so shorten it and send again. One worker id
(`muse-setup` here) names one piece of work across its
started and its finished. The server stamps the event's
ingress from the surface it verified. `--surface` supplies
the endpoint and the credential, and the serve takes the
desk, Muse, from the surface's row.

Have your Muse publish the pair now, for the work of
standing the chain up — that pair is the enrollment proof
and the walk's first real movement in one.

Verify: each publish answers with the event's `seq` —
two receipts, the started's lower than the finished's.
