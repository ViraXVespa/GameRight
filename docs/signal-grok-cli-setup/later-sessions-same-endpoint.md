## Later sessions, same endpoint

The surface configuration stays where `surface-setup`
wrote it. A later session passes `--surface grok-cli`,
and the credential refreshes itself. It never writes the
credential into the repo, the project file, an MCP
environment, an event, or a comment.

On this PC:

```console
$ gameright signal publish worker.started \
    --summary "Taking up the work" \
    --line "Taking up the next piece of work" \
    --worker grok-cli-<work> \
    --repo owner/repo --issue N \
    --source-key grok-cli:<work>:started \
    --surface grok-cli
```

The finish uses the same worker id, the same desk, and
`grok-cli:<work>:finished`. The summary names the proof
a reader can open. A failed piece of work gets its
finished too.

The board will show the pair. Nothing in the chain turns
that pair into the desk's next instruction. This desk
reads its own finished line and chooses its own next act,
or it does not. No orchestrator does it.
