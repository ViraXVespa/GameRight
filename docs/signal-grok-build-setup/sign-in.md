## Sign this desk in

This desk signs in as the `grok-build` surface, with a
GitHub App of its own ([signal-surface-auth.md](../../design/signal-surface-auth.md)).
Every corner does this once, before its first publish.

On the deployment's host, the owner registers the App and
enrols the surface:

```console
$ gameright signal surface app --surface grok-build
$ gameright signal surface enroll --deployment ~/signal-deployment \
    --surface grok-build --client-id <App client ID> \
    --client-secret-file <file holding the client secret> \
    --owner <the owner's GitHub login>
```

`surface app` prints the App's settings. The owner creates
it at https://github.com/settings/apps/new with Device Flow
on, expiring user tokens on, the webhook off and no
permissions. The client secret stays on the host in a 0600
file. The running serve picks the enrolment up at once.

On this desk's machine:

```console
$ gameright signal surface-setup --surface grok-build \
    --serve-url http://127.0.0.1:8790 --client-id <App client ID>
```

The command writes `~/.config/gameright/surfaces/grok-build.json`
(surface `grok-build`, local shape, desk `Grok Build`, the
serve URL) and prints a GitHub device code. The owner opens
https://github.com/login/device and enters it. The sign-in
is kept beside that file and refreshes itself. It stays out
of the repo, out of `.grok/config.toml`, and out of chat.

If the sign-in lapses, run `surface-setup` again with the
same `--surface` and `--serve-url`.
