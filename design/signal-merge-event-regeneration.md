# The merge-event regeneration

Status: record
Read when: signal — The merge-event regeneration

The record of the merge-event regeneration — the form
GR #2027's decoupling doctrine superseded whole: no
standing pusher stands, CI is a conformance gate and
generates nothing, the merge act performs only the
necessary generation, and the renders are produced at
the Pages publish (the on-demand render standing as
`gameright setup merge-render`). The standing design
is `design/decoupling.md`. The `merge-regen` command and
its module were removed with the journal read path
(GR #2212, 2026-12-27). What follows stands as the
superseded form's own account.

A generated surface derives from the tree's sources, so
every merge into a watched branch can stale the surfaces
the branch carries — and until this leg landed, the cure
was a seat's: the next PR to touch a shared generated
file paid a manual merge-up and re-derivation by hand
(the specimen stands on issue #1591's face: two sibling
PRs re-derived the same baselines over the same main,
and the second landing stranded the first's branch).
The direction's fifth leg makes the merge itself the
trigger: programmatic signal events regenerate the
generative files whenever a PR merges into a configured
target branch.

The trigger (`gameright signal merge-regen`,
`mergeregen/`) is a chain consumer in the one-shot
form the figure reconciliation pass set: a run reads the
journal forward from its cursor for `pr.merged` events
on the configured repos, and each merge resolves live
before any act — the PR's own record names its base
branch and its merge commit, and the fire judges those,
never the event's summary prose. The targets stand in a
record the deployment declares (`regen_targets`, or a
`--targets` file): per repo, the branches whose merges
fire, the managed checkout the act renders in, the
remote, and the render identity where the record
declares one. A merge into a branch the target does not
configure is named in the run's report and earns no
event — it is not this trigger's fire.

The act is the standing render act itself —
gameright-core's `generate_all_run`, the remake half of
`gameright setup generate` — reached, not duplicated.
The trigger positions its managed checkout (its own
tree, never a seat's) at the target branch's current
head, the merged tree as it stands with the merge
commit inside it, and runs the remake with no pull: the
positioning is the pull. What the renders changed is
committed to the branch and pushed, under a declared
render identity — the target's record names it, or the
checkout's own git configuration carries it; where
neither stands the act refuses in plain words rather
than authoring a commit under a name nobody declared.
The freeze is the merge (the design record for the
flow, `design/freeze-pull-generate.md`); the record
there named a push-fired workflow as the trigger, and
the journal form supersedes it on the direction's word,
with a safety the push form had to buy with path
exclusions: a render commit is a push but not a merge,
so a trigger keyed on the merge event cannot loop on
its own output.

Every fire earns exactly one outcome event in the
journal, keyed `regen:<repo>:pr:<n>`: `regen.rendered`
(the act regenerated and committed; the render commit,
the positioned head, and the remade surfaces stand in
its record), `regen.current` (the read fired and the
merged tree already stood current — the stand-down as
its own journal fact, not an absence), or
`regen.failed` (the live read unreadable, the PR
standing unmerged under its own merge event, the
checkout dirty or unpositionable, no identity declared,
the render refused, the commit or push refused — the
failure's plain words stand in the event). A failed
fire lags the surfaces, never breaks the sources: the
merged tree stands regardless, the failure stands in
the journal where it is seen, and the next merge's fire
re-derives the whole tree, with the hand cure
(`gameright setup generate` in the checkout) beside it.
Idempotence is derived, not remembered: an outcome
stands in the journal under its fire's key, and a run
that re-reads a merge — its cursor written after the
outcome, or lost — finds the outcome in its own window
and stands the fire down; the cursor is a reading
bound, never the record of what fired. The run writes
no receipt for itself (GR #1728, the receipts rule):
the fires' outcomes stand in their own events, and the
run that carried them is a successful firing, which
stands untracked.

What the trigger does not carry: the deployment's
standing cycle that calls it, the live targets record's
contents, and the render identity's push standing under
branch protection are the deployment act, named in the
landing record on issue #1591 — the build lands the
trigger and its record; the wiring is a separate,
stated act, as the figure pass's adoption was.
