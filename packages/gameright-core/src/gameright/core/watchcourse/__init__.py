"""watchcourse — the stale-PR merge-up and regeneration
course (issue #1929).

The course mechanizes the settling seat's fallback
form. A pull request can stand red for one reason
alone: the base moved under it, and its generated
surfaces and baselines lag the landing — the baselines
refusals and forked chains, stale generated surfaces,
the catalogs class, the moved ratchets, across however
many checks carry them. The standing generated-stale
form (issue #1846) covers only the PR failing solely
the ``generated`` check; the treadmill specimen
(issue #1811's settling record, PR #1863) stood red
across four checks at once — prove, generated, tests,
affected-tests — every one of them staleness in its
ground, and the course a seat ran by hand over it
raced a main that lands hourly until the desk settled
the PR by closing it unmerged with the build
preserved. This module is that course, unattended.

The course is a read door in the standing shape. It
reads the board itself — the PR, its head's check
runs, and every failing check's own lines (its
annotations and its job log) — and speciates the red
from those lines, never from a check's name alone,
through a closed set of tells drawn from the standing
tools' own vocabularies: the baselines derivation's
refusals and the banked-record states, the generated
surfaces' stale statements, the catalogs check's
derived-content payload. A check speciates as the
staleness class only when every failure block and
every failure-stating line in it carries a tell; a
check whose red carries no tell — a failed case, an
exception no tell names — stops the course before any
git act, and the stop, with the lines read, is stated
on the PR's face. Lines that state no ground (the
verdict lines, the suite headings, the runner's own
carriage) are never judged as grounds, mirroring the
prove triage's discipline: the heading is judged by
its body, the RESULT line is the verdict, not the
reason.

A speciation that stands whole completes the
stale-course condition in the verdict core — the read
is recorded for the head (``watchverdict.
note_stale_course``) and the transition fired from
this door alone, never from a settle path, because no
delivery carries the speciation — and the reconcile
act serves it in its course form: the merge-up, the
regeneration, the record-by-record re-bank in the
derivation's own form, the verify read, and the
course's re-proof of the failing checks' local forms
over the composed tree, all before the push. The
course never lands or merges the PR it serves, and
never cures a defect it meets: it stops, and the stop
stands on the PR's face.

The command form registers an unregistered PR under
the course's own destination in the act — the
registration is how the act's events carry a
destination, and ``watch unregister`` reverses it —
and says so on its output. The seams (the board read,
the act, the record, the re-proof) inject for the
suite's proof, as the reconcile act's do.
"""
from __future__ import annotations
import subprocess
from .board import default_board  # noqa: F401
from .course import (
    reconcile_course_command,  # noqa: F401
    run_course,  # noqa: F401
)
from .speciate import (
    STALE_TELLS,  # noqa: F401
    speciate,  # noqa: F401
    speciate_check,  # noqa: F401
)
