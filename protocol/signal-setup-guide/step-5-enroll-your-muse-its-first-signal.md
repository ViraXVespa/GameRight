## Step 5 — Enroll your Muse: its first signal

Your Muse is already enrolled as an agent (step 2);
this step is its first movement, published under its own
name with its own token. Hand your Muse two things: its
token's file (`~/signal-deployment/muse.token` — it reads
the value there; the value never needs to pass through
you), and these commands. At the start of a piece of
work, it publishes a started:

```console
$ gameright signal publish worker.started \
    --summary "Standing up the chain" \
    --line "Standing up my signal chain" \
    --desk muse --worker muse-setup \
    --url http://127.0.0.1:8790 --token <muse's token>
```

and at the work's end, its finished:

```console
$ gameright signal publish worker.finished \
    --summary "The chain stands" \
    --line "My signal chain stands" \
    --desk muse --worker muse-setup \
    --url http://127.0.0.1:8790 --token <muse's token>
```

The form, in one breath: the `--line` is the worker's own
line about the movement, plain language, **at most 15
words** — over the limit the publish is refused, never
trimmed, so shorten it and send again. One worker id
(`muse-setup` here) names one piece of work across its
started and its finished. The server stamps the event's
ingress from the token it accepted. The surface names
itself with `--desk` and `--worker`, not a second token.

Have your Muse publish the pair now, for the work of
standing the chain up — that pair is the enrollment proof
and the walk's first real movement in one.

Verify: each publish answers with the event's `seq` —
two receipts, the started's lower than the finished's.
