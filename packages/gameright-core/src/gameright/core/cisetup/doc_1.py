from __future__ import annotations


DOC_1 = """A routes.yaml that is present but unreadable, or a code_roots /
file_types declaration the readers refuse, is a problem in plain
words and the command fails without writing: a broken declaration
is reported, never silently defaulted past — the same rule the
checks themselves keep.

Write discipline, in the house style: the generated file is plain
YAML, generated once and owned thereafter. An existing workflow
that differs from a fresh generation is a plain-words refusal
(nothing written) unless ``--force`` overwrites it deliberately;
an identical one is a PASS ("already set up"). ``--check`` is the
drift read: PASS while the installed file is what the current
tree and this gameright version would generate, FAIL in plain
words when it is stale or missing, and it never writes. The YAML
is emitted as text — core is stdlib-only, and generation needs
no YAML parser. Other CI systems get no generator: docs/setup.md
lists the raw commands the workflow runs, so GitLab/Jenkins
users wire the same checks by hand.

The drift read judges against the render *as deviated*
(issue #846): a tree may record its deviations from the
generated workflows in ``design/ci-deviations.toml`` —
jobs removed from, or added to, a generated file, each
with its reason — and ``--check`` then judges the pair
against the declared state, naming the declarations in
effect on a passing read. A declaration that stops
matching its record (the render no longer emits the
removed job; the added job now comes from the generator;
the deviation is not in effect in the file) is itself a
named finding, and a declaration file that cannot be
read refuses the read in plain words. The declaration,
its judgement and the workflow-text block machinery live
in :mod:`gameright.core.cideviations`; generation still
renders the undeviated pair, and the write paths here
are unchanged.

The same register carries the tree's remainder records
(issue #1734): ``[[remainder]]`` entries naming the
hand-owned workflows that stand outside the generated
set and interact with it — their file, their class in
the tree's own words, and their reason. The drift read
judges them beside the deviations: each named file must
stand in the tree, the records in effect are named on a
passing read, and a record whose file has gone is a
named stale finding, so the register and the tree's
workflow files agree or the read says where they do
not. Remainders never enter the render — they are the
register's account of the hand-owned remainder, not an
instruction to generation.

The checks workflow the generator emits carries the
classify form (issue #1734, its rendering in
:mod:`gameright.core.ciworkflow`): where the tree's
affected-tests surface earns its job, a ``changes`` job
stands ahead of the jobs, classifying each pull request's
changed paths, and the suite-running job's steps stand
down inside it when the change stands entirely in the
no-tests class — the classify job of the harness's own
hand-written ci.yml (issue #1399) adopted into the
generator, fail-safe and inside the run, so the form a
regeneration propagates is the form the harness's own
repo proved by hand.

The auto-render's authoring role stands retired (issues
#1307, #1308): the workflow that re-rendered the tree's
generated surfaces on every push to the default branch
and committed the result back — by direct push, or as a
landing-cure pull request from the standing cure branch
where branch protection refused the push (issue #1012) —
is gone, and with it every bot-authored commit and
bot-authored pull request this command produced.
Generation rides commits now (issue #1213): the
pre-commit hook regenerates the surfaces a commit touches
and stages what they change into the commit being made,
so the surfaces travel with the change that causes them.
What CI does with generated surfaces is verify-only
(issue #1307): the checks workflow's generated-surfaces
job runs ``gameright setup verify``, the one read that
renders every declared surface in a scratch worktree of
the judged tree and fails a stale committed copy by name,
authoring nothing. A tree still carrying
``.github/workflows/gameright-autorender.yml`` carries
the retirement's leftover: ``setup ci --check`` names it
as such, and no fresh generation produces it. The
surfaces the retired runner kept fresh keep their
render law wherever they render — the hook, the verify
read, the merge resolver: each render runs twice and
must settle, the double-render idempotence law, so a
render that cannot settle fails instead of being carried.

"""
