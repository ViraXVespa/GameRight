## Step 5 — Enroll your Muse: its first signal

Your Muse signs in with a GitHub App of its own. Print
the App's settings and create it on GitHub:

```console
$ gameright signal surface app --surface muse
```

Save the App's client secret to a 0600 file on this
machine, then enrol the surface and sign it in:

```console
$ gameright signal surface enroll --deployment ~/signal-deployment \
    --surface muse --client-id <App client ID> \
    --client-secret-file <secret file> --owner <your GitHub login>
$ gameright signal surface-setup --surface muse \
    --serve-url http://127.0.0.1:8790 --client-id <App client ID>
```

`surface-setup` writes the surface configuration and
prints a device code. Approve it at
https://github.com/login/device. Hand your Muse these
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
the endpoint, the credential and the desk.

Have your Muse publish the pair now, for the work of
standing the chain up — that pair is the enrollment proof
and the walk's first real movement in one.

Verify: each publish answers with the event's `seq` —
two receipts, the started's lower than the finished's.
