"""diff-drift / diff-claim / diff-stale — the diff-semantic prove checks.

Issue #546: the demo's prove (WhatDwellsBelow-demo,
``tools/lib/checks/check_prove.py`` over ``prove_graph.py``)
judged the diff itself, beyond running checks, in three failure
classes — and only the class *names* migrated (issue #277, as
verdict vocabulary on the load-graph / contracts / catalogs
checks). These three checks are the detectors themselves,
generalized to any tree: each reads its evidence from the diff
and the tree — never from the change's prose about itself — and
reports findings under its own class:

    diff-drift  (class drift) the diff removed a nameable thing
                — a path, a function, an argparse flag, a JSON
                data key — that a surviving file still names.
    diff-claim  (class claim) a new comment or docstring line in
                a changed code file names a module this diff did
                not touch: the comment claims a relationship the
                change does not have. A prose line the same
                diff removed elsewhere is a moved line, not a
                new one, and never claims.
    diff-stale  (class stale) a changed module's docstring or
                help text changed, and an untouched dependent
                that describes it repeats a token of the new
                prose: the dependent's description may now be
                stale, and the diff did not update it.

Generalized, not ported — the demo's detectors ride its own
project surface, and what is *that surface* stays behind: the
entry-table subcommand kind (the demo's tools declare COMMANDS
tables; a GameRight tree's command surface is its registry, and
the catalogs check already judges it), the GDScript node /
group / member kinds (scene-tree names, not a general tree's
vocabulary), and the signature kind (the demo itself carries it
as REVIEW — advisory, never a failure — so it is not a detector
here). What migrates is the three judgements and their evidence
shapes, in this package's idiom: plain functions over a tree,
selected by the prove umbrella like every other check, their
triggers and classes the ruleset's to tune (issue #277).

The scan scope is the tree's text files, minus the historical
record: files under a ``changelog`` or ``archives`` directory
are not scanned for surviving names — a changelog entry naming
a removed thing is the record doing its job, not drift (the
demo's skip list, generalized from its two paths to the shape).
The baselines' machinery record stands outside the judged
text by the same shape (issue #1873): files under a
``baseline-records`` directory are the ratchet's own record —
their raise reasons quote the tokens of the growth they bank,
by design — judged by the baselines judge's own currency,
never prose standing for a reader, so a token they quote is
not a dependent repeating it. The record's ledger form
stands in the same exemption (issue #2098): the growth
records under the ledger's ``baseline-growth.d`` directory
and the rendered ledger itself at ``design/baseline-growth.json``
— the homes the baselines machinery itself declares, read
from its own paths, so a tree whose record stands in the
ledger form is not judged on it either.
A drift hit the tree knows is deliberate — a test fixture that
must name the old form to reject it — is confessed per tree in
the ruleset: the diff-drift entry's ``allow`` list carries
``file|symbol`` pairs, and a hit on an allowed pair is not
reported (the demo's ``drift_allow`` in prove_rules.json, in
this tree's ruleset idiom). A line stating such a pair — the
confession's own text, in the ruleset file itself — is not a
naming either: the judge does not indict its own exemptions.

A generated surface's declared output is never a removal
(issue #1747): a change set that untracks one — a baseline's
folded JSON, the MCP catalogue, the rendered site — changes
its form from committed copy to materialized instance, and
the tree goes on naming it because the machinery goes on
producing it. The generated-surfaces verify read judges
that form; this check judges removals, and a declared
output's untracking is not one. The exemption reads the
new tree's own declarations, and a tree whose surfaces
cannot be read keeps every removal judged, as before.

The diff read is the umbrella's own change set: the working
tree against HEAD by default, or the caller's range
(``A..B`` / ``A...B`` / a single rev against the working tree),
exactly as ``prove_diff`` resolves changed paths. Untracked
files count as pure additions. Each check re-reads the diff it
judges; the reads are git plumbing over the change set only,
and the survivor scan touches text files only.
"""
from __future__ import annotations
from .diff import (
    diff_claim,  # noqa: F401
    diff_stale,  # noqa: F401
)
from .drift import diff_drift  # noqa: F401
from .dependents import _load_diff  # noqa: F401
