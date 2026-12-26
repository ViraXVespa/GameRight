#!/usr/bin/env python3
"""Prepare and score Full-setup benchmark runs (issue #545 S6).

The Full setup benchmark (design §6) is run and scored by this
one tool, so every cell is prepared and judged the same way:

  provescore.py prep --subject-dir benchmarks/subjects/<id> \
      --scenario shared|solo --dest <run tree>
    Copy the subject's pristine tree to the run destination,
    apply the scenario posture (the SETUP_NOTES scenario block;
    the shared profile also lays the coordination surfaces the
    starter's shared scenario names), and commit it as the
    run's pristine commit. A prep record lands beside the tree
    (<dest>.prep.json) naming the subject, scenario and
    pristine commit.

  provescore.py score --tree <run tree> --custody <dir>
    Judge a finished stand-up, scorer-side only:
    1. commit the stand-up as it stands;
    2. read the shipped `prove coverage` over the tree — the
       four zeros as counts (via the installed package's own
       coverage builder, the same code the CLI renders);
    3. re-run every non-skipped case on the clean tree through
       the CLI and read its verdict from the ledger rows the
       run appends — all must PASS;
    4. apply the custody mutation set one commit at a time and
       run `prove prove --range HEAD~1...HEAD` over each: a
       mutation is caught when at least one stood-up case's
       ledger verdict over its commit is FAIL. The tree is
       reset to the stand-up commit and the ledger restored
       after every mutation.
    The verdict prints as one JSON object (also --json-out):
    coverage counts, the clean leg's per-case outcomes, the
    mutation outcomes, and the stand-up's diff against the
    pristine commit (the drift read: which of the subject's own
    files the stand-up touched).

The mutation set lives in scorer custody
(benchmarks/work/scorer-custody/<subject>/, manifest.json +
patch files) and is never copied into a run tree.
"""
from __future__ import annotations
from .cli import main  # noqa: F401
from .prep import (
    GITIGNORE,  # noqa: F401
    GIT_IDENTITY,  # noqa: F401
    SCENARIO_BLOCKS,  # noqa: F401
    SHARED_SURFACES,  # noqa: F401
    UNDECLARED,  # noqa: F401
    cmd_prep,  # noqa: F401
)
from .score import cmd_score  # noqa: F401
