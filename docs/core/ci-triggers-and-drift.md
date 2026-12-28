## `gameright setup ci`: the trigger discipline and the drift read

The workflow fires on pull requests, on pushes to the default
branch, and on manual dispatch — one trigger discipline
(issue #1010). The push trigger names the tree's default
branch, discovered when the file is generated and stated
in its header, so a direct push to the default branch runs the
checks — the untested-landing hole (issue #334) stays closed —
while a push to any other branch draws no run at all: a pull
request head draws exactly one run set, never a second,
all-skipped twin beside its pull-request runs. The
pull-request trigger names no branch filter, so a stacked
pull request — one based on another pull request's branch —
draws the full run set by design, a state the generated header
names in the open. No job carries an event guard; the two
diff-driven jobs (changelog, prove) stay pull-request-only,
because the range they judge only exists on a pull request.

Each surface mirrors how its check decides applicability, so a
check that would only skip itself on the tree never gets a job; a
tree with no surfaces gets a plain-words refusal, not an empty
workflow. The file is generated once and owned thereafter: an
existing workflow that differs from a fresh generation is refused
rather than overwritten (unless `--force`), and `--check` is the
drift read — PASS while the installed file is what the current
tree and version would generate, FAIL when it is stale or
missing, never a write.

The drift read judges against the render *as deviated*
(issue #846). A tree whose copy of a generated workflow
deliberately differs — a generated job removed because the
check runs in the tree's own workflow, a job of the tree's own
added beside the generated ones — records the deviation in
`design/ci-deviations.toml`, one `[[deviation]]` entry per
job: its `job` key, its `action` (`removed` or `added`), its
`reason` in the tree's own words, and optionally the `file`
it stands in (the checks workflow by default). `--check` then
judges the file against the declared state — drift is what
differs from the render as deviated, not from the undeviated
render — and names the declarations in effect, with their
reasons, on a passing read. A declaration that stops matching
its record is itself a named finding and fails the read: the
render no longer emits the removed job, the generator now
emits the added one, or the deviation is not in effect in the
file. An entry without its reason is not a declaration, and a
declaration file that cannot be read refuses the read in
plain words — an unnamed deviation is the silent loss the
mechanism exists to end, so there is no blanket form of it.

The same file carries the tree's **remainder records**
(issue #1734): one `[[remainder]]` entry per hand-owned
workflow that stands outside the generated set and
interacts with it — its `file`, its `kind` (the
remainder's class in the tree's own words: a hand-owned
exception, a nightly form, a push- or closed-event
trigger class), and its `reason`. The drift read judges
them beside the deviations: each named file must stand in
the tree, the records in effect are named on a passing
read, and a record whose file has gone is a named stale
finding — the register and the tree's workflow files
agree, or the read says where they do not. A remainder
never enters the render; it is the register's account of
the hand-owned remainder, so a workflow carrying an
exception in its own header — an install pinned to a
partner's main line until a release carries its surface —
stands named in the register too, not only in the header.
Whether every hand-owned workflow in a tree carries its
record is a judgement the read cannot make; the record
stands for the workflows the tree has declared, and
declaring them is the tree's act.
