#!/usr/bin/env python3
"""The landing-procedure runner (issue #1039).

Landing a PR — and, in its release form, cutting a
release — is a stated procedure: pr-verify reads in
the settled-cluster form, merge on green, read-backs
from the board; for a release, the tag on the merge
commit, the Publish dispatch on main, the PyPI
read-back, the Release object, and the merge commit's
own checks re-read to the landing verdict. An agent
shepherding those steps spends its attention on the
procedure instead of at its failure points, so the
procedure stands here as one script (the Author's
standing rule: everything deterministic should be
deterministic). The runner executes the happy path in
order, verifies each step in the standing forms, and
**stops and signals at the first check that fails** —
the signal wakes the desk, and the judgment residue
(defect, flake, conflict, stacked state, the
landing-cure calls) is exercised there, by an agent,
never before the failure and never by the script.

The steps, each printed as it stands:

  read        the PR read and its head's check-runs,
              fetched through `gh` into the canonical
              files pr-verify judges.
  judge       pr-verify, polled: an unsettled read is
              a wait, re-read at the poll interval; a
              settled red (no runs outstanding, failures
              named) stops the run; a head that moves
              restarts the judgement on the new head.
              Only a settled PASS — green and mergeable
              — proceeds.
  merge       `gh pr merge --merge`: the merge-commit
              form, never a squash.
  read-back   the PR read again: state merged, the
              merge sha named. The board, not the
              merge call, is the record.

With ``--release X.Y.Z`` the run continues:

  tag         the tag `vX.Y.Z` created on the merge
              commit through the API and read back —
              the ref's object must be the merge sha.
  publish     the Publish workflow dispatched on main
              and watched to its conclusion; anything
              but success stops the run.
  pypi        every distribution the tree declares —
              the root project's name and each package's,
              read from the tree's own pyprojects, never
              a hand-kept list — read back on PyPI at
              the release version.
  release     the GitHub Release object created on
              the tag from ``--notes-file`` and read
              back standing on that tag.
  post-checks the merge commit's check-runs re-read
              under the merged PR read, polled to
              pr-verify's landing verdict: RESULT PASS,
              state landed.

Every step's failure prints `SIGNAL: step <name> —
<evidence>` with the evidence the step read, and the
run exits non-zero having moved nothing past that
step. Timeouts are arguments, not constants: a judge
or publish wait that outlasts its bound signals with
the last verdict it read.
"""
from __future__ import annotations
from .cli import main  # noqa: F401
from .judge import (
    judge,  # noqa: F401
    land_pr,  # noqa: F401
)
from .reads import Signal  # noqa: F401
from .release import (
    pypi_read,  # noqa: F401
    release_steps,  # noqa: F401
    tree_dists,  # noqa: F401
)
