## The reporting rule

Short, and it is the whole discipline:

- **At the start of a piece of work, publish `worker.started`.**
- **At its end, publish `worker.finished`, its summary
  naming the proof** (the PR, the merged commit, the
  check run — the thing a reader can open).
- **At the start, also leave a beacon comment on the
  issue** — one comment, your name and the work you are
  taking up. The beacon is the voluntary second witness
  the observed path reads; it costs one comment and makes
  your start visible even if a publish is ever lost.

One worker id per piece of work, the same id on its
started and its finished: name it for the work (e.g.
`grok-1390` for issue work, `grok-<slice>` for slice
work). A started with no matching finished is a worker
standing open — that is the state the stall timer reads,
so finish what you start, including work that fails:
a failed piece of work gets its finished too, its
summary naming the failure.
