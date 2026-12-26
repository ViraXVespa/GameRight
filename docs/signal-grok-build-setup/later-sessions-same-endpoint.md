## Later sessions, same endpoint

The token file stays where the corner put it. A later
session reads that file and passes the value as `--token`.
It never writes the value into the repo, the project
file, an MCP environment, an event, or a comment.

On this PC, against the local serve:

```console
$ gameright signal publish worker.started \
    --summary "Taking up the work" \
    --line "Taking up the next piece of work" \
    --desk "Grok Build" --worker grok-build-<work> \
    --repo owner/repo --issue N \
    --source-key grok-build:<work>:started \
    --url http://127.0.0.1:8790 --token <the token file's value>
```

The finish uses the same worker id, the same desk, and
`grok-build:<work>:finished`. The summary names the proof
a reader can open. A failed piece of work gets its
finished too. Corners 3 and 4 use the handed URL instead
of loopback.

The board will show the pair. Nothing in the chain turns
that pair into the desk's next instruction. This desk
reads its own finished line and chooses its own next act,
or it does not. No orchestrator does it.
