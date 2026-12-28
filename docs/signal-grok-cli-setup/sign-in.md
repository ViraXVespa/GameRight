## Sign this desk in

This desk signs in as the `grok-cli` surface. The whole
signal system shares one GitHub App, `gameright-signal`,
and this desk's identity is its row in the layer's
`surfaces` table ([signal-surface-auth.md](../../design/signal-surface-auth.md)).
Every corner does this once, before its first publish.

Once per deployment, the owner configures the App on the
deployment's host. `gameright signal surface app` prints
its settings. With the client secret saved to
`~/signal-deployment/gameright-signal.secret` (mode 0600):

```console
$ gameright signal surface app --deployment ~/signal-deployment \
    --client-id <gameright-signal client ID> --owner <the owner's GitHub login>
```

On this desk's machine:

```console
$ gameright signal surface-setup --surface grok-cli \
    --serve-url http://127.0.0.1:8790 --client-id <gameright-signal client ID>
```

The command writes `~/.config/gameright/surfaces/grok-cli.json`
and prints a GitHub device code. The owner opens
https://github.com/login/device and enters it. The sign-in
is kept beside that file and refreshes itself. Setup also
generates this desk's verifier in `grok-cli.verifier`
(mode 0600) and prints its hash. Both stay out of the repo,
out of `.grok/config.toml`, and out of chat.

Nothing follows on the deployment's host: enrolment
completes at this desk's first verified presentation —
the serve stores that hash when the desk's first signed
request verifies under it. The running serve picks the
enrolment up at once. If the sign-in lapses, run
`surface-setup` again with the same `--surface` and
`--serve-url`; the verifier stays the same.
