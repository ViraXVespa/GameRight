## Step 4 — Serve the endpoint

```console
$ gameright signal serve --deployment ~/signal-deployment
```

The serve runs in the foreground. Leave it running —
background it with your shell's job control or your
service manager when the walk is done; the deployment is
not up while it is not running.

Verify, from a second shell:

```console
$ curl http://127.0.0.1:8790/health
{"events": 1, "chain_ok": true, ...}
```

`chain_ok: true` is the journal answering whole. (The
one event is step 2's `deployment.started`.)
