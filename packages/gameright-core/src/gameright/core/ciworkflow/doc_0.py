from __future__ import annotations


DOC_0 = """The checks-workflow text ``gameright setup ci`` generates.

The rendering half of :mod:`gameright.core.cisetup`: the detected
surfaces in, the checks workflow's text out. Detection, the write
discipline, and the sweep workflows live in cisetup; what a
generated job looks like lives here.

Step ordering inside the emitted jobs follows the CI direction
(2026-12-09, issue #259): steps that are not order-dependent run
shortest first; dependent steps keep their required order. Every
job emitted here is a pure dependent chain — checkout,
setup-python, the pip-cache restore, the latest install, the
resolved-version report, then the job's single check. The test
suite pins the property: it classifies every emitted step, and
a future step outside the chain must be duration-classified
there and emitted shortest-first among the job's independent
steps, or the suite fails.

The install is unpinned (issue #392): a generated workflow
takes the latest published gameright at run time, never the
version that generated it — a consumer frozen to its
generating version was the staleness class this abolishes (it
stranded DepthDriver on a stale harness until a release and a
re-pin rescued it). Provenance replaces the pin's implicit
identity: every job reports the version it actually resolved,
in its log and its step summary, before its check runs, and a
job that cannot name its version fails at that step instead of
proving against an unnamed substrate.

The home form is the standing exception (issue #902): in the
harness's own tree the judge and the judged are the same
product, so its jobs install the checkout's own build instead
— no published copy stands between the tree and its verdict,
and the version report names the checkout's version and head.
What the published package proves is proved where the
published artifact is the subject: at release time and by the
release benchmarks, not by pull-request self-judgement.

Every run step is emitted as a literal block scalar
(``run: |``), never a plain scalar (issue #272): a plain scalar
is read under YAML's comment rule — a ` #` starts a comment and
silently truncates the value — so a step citing an issue would
reach the runner cut in half (the failure DepthDriver's issue
#906 found). The block-scalar discipline removes the shape.
The test suite pins the round-trip, including a step whose
text cites an issue.

The workflow fires on pull requests, on pushes to the
default branch, and on manual dispatch — one trigger
discipline (issue #1010), superseding issue #334's
job-guard form. The push trigger names the tree's default
branch, discovered at generation and stated in the
generated header, so a push to any other branch draws no
run at all: a pull request head draws exactly one run
set, the pull-request one. (Issue #334's form admitted
every push and let each plain job guard itself by ref, so
every push to a PR branch drew a second, all-skipped run
whose skipped check runs stood paired with the
pull-request run's real ones — the twin clusters a
name-grouped read could collapse into a false green,
issue #963's specimen.)
The pull-request trigger carries no branch filter, by
design: a stacked pull request — one based on another
pull request's branch — draws the full run set like any
other, a designed state the generated header names in the
open, not an absence. The jobs sort by kind, not by
guard: the diff-driven jobs need a base to diff against.
The changelog and affected-tests jobs take theirs from
a pull request, so they run on pull requests and
dispatch. The prove job's base is the event's own — a
pull request's base ref, or a push's before, the tree
the change landed on — so the prove job runs on every
event the trigger admits, and a landing is judged over
the change set a pull-request board would have judged,
on whichever event carried it (issue #2203: a prove job
gated to pull requests left a direct push's prove
surfaces unjudged, and every later board inherited the
debt as its own red). The plain tree checks run on
every event the trigger admits. A direct push to the
default branch still lands checked — issue #334's hole
stays closed — because the push trigger admits it.

The affected-tests job (issues #844, #868) stands with the
diff-driven jobs on the same terms: its selection reads the
change set against the base ref, so it runs on PRs only —
beside manual dispatch in the published form.

The affected-tests job alone carries provisioning steps
(issue #907, :mod:`gameright.core.ciprovision`): it is the
one generated job that runs the tree's own test suites, so
it stands up the external programs the tree's deps
declarations name — the apt set and the pinned Godot
fetch, derived from the tree's aggregate by the caller —
between its version report and its run. The same
derivation installs the tree's own declared Python
requirements (issue #1435): where a requirements.txt
stands at the tree's root, the job installs it last
among the provisioning steps, immediately before the
run — the suites import what the file names, and the
gameright install cannot carry the tree's environment.
The other jobs
judge with the gameright install alone and need no
machine but the stock runner; this one's verdict is the
suites', and the suites shell out. In the published form
the provisioning steps stand down on the carry probe with
the fetch and the run: no provisioning for a run that
will not happen.

"""
