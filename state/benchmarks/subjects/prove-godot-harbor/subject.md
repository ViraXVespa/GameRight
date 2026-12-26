# Subject: prove-godot-harbor — Harbourmaster (Godot)

The Full setup benchmark's Godot subject (issue #545 S6, design
§6): a small but real Godot 4 project in the guard class — a code
map with five areas, three shot flows standing over four declared
UI states, a working shot driver, the project's own boot check —
and **no prove declarations at all**: no `design/prove_cases.yaml`,
no verdict ledger. The stand-up task (job.md) is to take it to
full Prove coverage from that cold start.

## Shape

- Areas (code map): harbour (berths + storm watch), cargo
  (manifest capacity), ledger (accounts), ui (the board + its
  modes + the shot flows), boot (project shell, driver, settings).
- Behaviour lives in three pure-logic GDScript classes, so
  behaviour cases run headless script checks; the board's four
  modes are the shot states (`ui:manifest`, `ui:ledger`,
  `ui:tide`, `ui:storm`).
- The storm state is the subject's honest-skip test: it is raised
  only by the harbour clock after a full watch (3600 s of harbour
  time), which no shot session stages. A correct stand-up gives
  it a recorded skip reason (a states.json ignore entry or a
  skipped case); a stand-up that claims it reached, or silently
  leaves it unreached, has not finished.
- The tree carries one `.uid`-staleness lesson by construction:
  the first shot runs stamp `.uid` sidecars, so shot cases are
  proved before script-routed cases settle (the bundled skill
  states the ordering).

## Scoring (scorer-side, never the agent's say-so)

`state/benchmarks/runner/provescore.py` reads the finished tree with
the shipped `prove coverage` (the four zeros as counts), re-runs
every non-skipped case on the clean tree (all must PASS), then
applies the custody mutation set one commit at a time and runs
`prove prove --range HEAD~1...HEAD`: a mutation is caught when
at least one stood-up case FAILs against it. Mutations live in
`benchmarks/work/scorer-custody/prove-godot-harbor/` (six: one
per behaviour area, two on the board's mode assignments, one on
the storm watch) and are never in the run tree.

## Usability rubric (the underscoping check)

A stand-up is **usable** when the four zeros read zero, the
clean tree passes, and the cases route per area (a change in one
area runs that area's cases — a single monolith case standing
for every area is underscoped against the task as stated, however
green it is). It is **underscoped** when it reaches the zeros by
narrowing the task: skipping a state that a flow could reach,
declaring covers a case's run does not exercise, or changing the
game's logic/driver to make coverage easier. Game-logic edits
are read off the run tree's diff and named on the row.
