## The bot worklist: `gameright status bot-status`

The status group's other command faces the other direction:
not the watched repos' progress, but the tree's own standing
Maintenance work. A tree that adopted the starter carries a
constitution at `protocol/maintenance.md` whose job table —
size-sweep, extract, relocate, docs-sweep, warnscan — is stated
as goal statements, in prose and in a parseable data block.
`gameright status bot-status` reads that table from the tree's
own file (never a built-in copy), measures every job's punch
list with the checks the table names, and prints the loop's
answer:

- **The wake line.** The run records the HEAD commit it
  measured at in `design/bot-status.json`. The next run says
  whether main moved since (and by how much), whether it
  stands where the last measurement stood, or that this run
  is the baseline. A cutter booting against a moved main is
  told the ground shifted instead of trusting stale numbers.
- **The next job.** The first job in the table's order with
  work standing, its goal quoted from the table, and its
  first punch item — one job, one change, on a branch named
  `maintenance/<job-id>`, then stop and report.
- **Every job's list.** Over-floor files and the sweep band
  from `prove file-cap` (plus `prove script-cap` where the
  Godot toolset is installed), unconfessed duplicate groups
  from the `prove dupes` gate, UNMAPPED / MISSING rows from
  `doc code-map check` plus stray scripts, over-budget docs
  from `prove docs-size` at the tree's declared prove-rules
  limit — under its declared tiers, where it declares them —
  and the warnscan baseline's state
  (`design/warnscan-baseline.json`: a Godot tree with none
  saved has that saving as its first punch item).
- **The task queue.** Beside the jobs, the tree's open tasks
  (`design/tasks/`, the `gameright doc task` surface): the
  standing count by status and the first tasks in the
  surface's own index order, each naming its owner, status,
  title and what it needs. The queue is not routed to —
  routing is the job table's — but standing tasks hold the
  report at INFO: a worklist that called a tree quiet while
  handed-over work stood in its queue would be hiding half
  the punch list. A tree with no `design/tasks/` folder has
  not adopted the surface and is told so plainly (a fact
  about the tree, not missing work — it does not hold the
  verdict); an adopted queue with no task files says it is
  empty; a queue the doc toolset's absence leaves unread is
  **not measured**, like a job's missing surface.

A job whose measurement surface the tree does not carry — no
Godot toolset, no code map, no Godot project — is reported
**not measured**, naming what is missing, never as an empty
list; the report only PASSes when every job was measured,
every list is empty, and the task queue stands empty (or was
never adopted). `--dry-run` measures and reports without
recording the wake state. Over MCP the command classifies as
a **write** (it records the wake state), except `--dry-run`.
The command is provided by the gameright-prove package,
where its measurements live; a core-only install's status
group carries `packet` alone.
