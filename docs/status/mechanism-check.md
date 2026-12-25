## The checkpoint mechanism gate: `gameright status mechanism-check`

The cross-check judges the block; this gate judges the
checkpoint's **next steps**. The house rule (R6) is that
every next step names a live mechanism — a running worker, a
cron, a queue job, another named, checkable live thing — and
that a mechanism-less next step is a defect to report, not a
state to note. The gate mechanizes the rule the heartbeat
used to enforce by eyeball.

A next step is a line opening `Next step ... :` — the
checkpoint writes `Next step (live mechanism): <text>`, one
per program under its `## ` heading, and the heading is the
step's recorded context. The checkpoint's prose stays
hand-kept; the gate judges only the step lines' mechanism
references:

- A **board reference** (`#NNN`, or `owner/repo#NNN`)
  resolves against the watched boards through `gh`: open is
  **live**; closed or merged is **spent** (the named thing
  finished, so the step as written stands on nothing live);
  on no watched board is **unresolved**; a board that could
  not be read leaves the reference **unverified**, never
  absent.
- A **queue**, **cron** or **worker** reference resolves
  against the substrate command the config declares for its
  kind under `mechanisms:` (see *The wired report*, above):
  the queue's status output is read for its pending/running
  counts, a cron/worker command's non-blank lines are its
  live set. A kind with no declared substrate, or whose read
  fails, is **unverified** — named, but not verifiably live,
  and never counted as standing. A mechanism that is merely
  named is the failure this gate exists to refuse.
- A desk's claim→fix→verify→merge **loop** resolves against
  the boards themselves: live while any watched board
  carries live work in the cross-check's sense.
- The **owner herself** named as a mechanism (a release, a
  review pass) is its own class: a real named mechanism the
  check cannot mechanically verify — standing as recorded,
  never counted as verified.

Per step the verdict is `ok`, `unverified`, `human-gated`,
`dead` (every reference spent, unresolved or not-live), or
`bare` (no reference at all — the R6 defect). The section's
state is `sound`, `partial`, `defective`, or `no-steps` (the
checkpoint names no step lines at all — a named state, not a
pass). The named simplifications: a bare `#NNN` resolves
against the watched boards in config order, the first board
carrying the number deciding; the queue read verifies
standing work, not wedge detection; cron and worker
references judge at kind level, not by matching a named job
in the prose.

Like the cross-check, the gate runs in two forms over the
same inputs: inside `status report`, where the packet gains
a `mechanisms` section (per-step verdicts, the verdict and
note behind every reference, the substrates' state, the
read's provenance), the rendered report prints the section's
plain-words lines in its Active Work area, and the run's
fields carry `mechanism_check` and `mechanism_problems`;
and standalone as `gameright status mechanism-check`, which
reads the configured checkpoint, the boards and the declared
substrates, writes nothing, moves no watermark, and fails on
any state but `sound`, so the driver or the heartbeat can
gate on its exit.
