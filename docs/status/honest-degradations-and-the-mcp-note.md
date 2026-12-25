## Honest degradations, and the MCP note

Reads go through the `gh` CLI. No `gh`, no network, or an
unreadable repo degrades that repo's section only; if every repo
fails, the run's status is INFO (the packet still records the
failures) — never a PASS over nothing. `gh` is an optional dep
for exactly this reason (`gameright prove deps` reports it).

Over MCP, `status packet` classifies as a **write** — it writes
the packet file and moves watermarks — except `--dry-run`,
which writes nothing and classifies as a read. `status report`
classifies as a **write** the same way: it generates a packet.
`status active-check` and `status mechanism-check` (below)
classify as **read**s: they write nothing and move no
watermark.
See [core.md](../core.md) for core's other commands.
