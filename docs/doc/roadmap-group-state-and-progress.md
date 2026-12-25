## Roadmap group state, stretch work, deadlines and recording progress

**Group state is derived, never stored.** A group is `planned`
when it has no work items yet, `audited` when it has items and
none has started, `in-progress` when at least one piece is
started or done but not all are done, and `done` when every
piece is done — the state counts done pieces only, and
`pending-verification` (built, confirmation outstanding) never
counts as done. **Audited is the recommended — but optional —
step** between planning a group and working it: the pass that
splits the group into separate, planned, independently
tackleable work items. Nothing forces a group to pause there;
an item moving straight to `in-progress` moves its group with
it. Because the state is computed from the items at read time,
it cannot drift from them.

**Stretch work** is the bonus beyond the plan: a group or an
item marked `stretch: true` (an item is stretch when it or its
group is). While any non-stretch item is open, stretch work is
excluded from every total, percentage, summary line and the
badge; surfaces show it separately ("…and N stretch items
beyond the plan", a Stretch section in `ROADMAP.md`, a group
whose items are all stretch reading **Stretch**). When the last
non-stretch item completes, the roadmap enters its **stretch
phase**: stretch work joins the counts and the summaries say
so. In milestone mode this is the set-milestone-plus-bonus
shape — the plan is the non-stretch sequence, stretch
milestones sit beyond it; in pillar mode, stretch pillars track
side work that can be picked up opportunistically or after the
normal pillars clear.

**Deadlines and pace.** With `start:` and `deadline:` set,
`list`, `show` (with no `--id`, the roadmap summary) and
`ROADMAP.md` gain a pace read, always labelled an estimate:
expected progress by now (counted items × the elapsed fraction
of the period) against actual — **ahead / on pace / behind by
~N items** — and an estimated completion date projected from
the current burn rate. With only a `deadline:`, the read gives
days remaining, items remaining, and the rate needed to land on
time, with no verdict (there is no start to measure against);
with nothing completed yet it says "no pace yet" rather than
inventing a date. Pace counts the plan (non-stretch work)
until the stretch phase, then stretch work. It is a **fussy
estimation** by design — it counts pieces, not difficulty; an
item's weight flows through one function (default 1) so
difficulty ratings can land later without a rewrite. The pace
section of `ROADMAP.md` is a dated snapshot: it never counts
as the document being behind (everything else in the file is
read as before), and the landing regeneration refreshes it.

**Conditional subgroups.** Within a group, the open work in
`ROADMAP.md`'s what-remains list and in `list` output renders
grouped when — and only when — the group's items actually
split across more than one subgroup key. The key is an item's
`group:` when set, else its `needs:` (the CPU/GPU split is the
motivating case: `needs: none` work and `needs: gpu` work land
in different subgroups). Groups order no-hardware first, then
alphabetical. A group whose items share one key renders flat.
The README block stays at group granularity — it is a summary,
and stays one.

**Recording progress** goes through the tool, not through edits
to generated output. For a cited item, the recording act is on
GitHub — close the issue and the state follows at the next
generation. `pillar` / `milestone` and `add` append to the
source, `set` rewrites only the target item's field lines
(`--status`, `--milestone`, `--pillar`, `--issue`, `--manual`,
`--title`, `--needs`, `--subgroup`, `--stretch`, `--want`; an
empty `--needs`, `--subgroup`, `--issue`, `--manual`, or
`--want` clears the field, an empty group flag moves the item
to the holding pen, and `--stretch false` clears an item's
stretch mark). A stored `--status` matters as the offline
fallback for cited items and as the state itself for manual
items. Using the other mode's group flag refuses in plain
words. One spelling note: the item's subgroup field is written
with `--subgroup`, because `--group` is the CLI's own
phase-group selector. Edits are in place — comments and
unrelated lines survive, as do the file's BOM and line endings.
