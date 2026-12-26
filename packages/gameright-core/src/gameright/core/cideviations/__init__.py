"""Declared deviations for a tree's generated CI workflows (issue #846).

``gameright setup ci --check`` is the drift read over the
generated workflows: it compares the installed files
against a fresh generation. The generated header promises
"Generated once, owned thereafter — edit freely," but the
read's projection of *correct* was the undeviated render
alone, so a consumer whose deviations stand on the
record — WhatDwellsBelow #157: two generated jobs
removed, deliberately — got a permanently meaningless
read: the check always reported drift, so it reported
nothing, and the consumer hand-wrapped the shipped check
with a local script standing between it and the tree.

Beside the deviations, the same file carries the tree's
**remainder records** (issue #1734): the hand-owned
workflows that stand outside the generated set and
interact with it — a workflow carrying an exception to
the generated form's discipline in its own header, a
hand-kept scheduled form of a generated judgement, two
judgements under near-identical names in the tree's two
workflow sets, the workflows whose triggers are events
the checks workflow never fires on (pushes to the
default branch, closed pull requests, schedules). One
entry per workflow:

    [[remainder]]
    file = ".github/workflows/nightly.yml"
    kind = "nightly form"
    reason = "the checks workflow's jobs in scheduled
    full form, kept in sync by hand"

``file`` is the workflow's path in the tree; ``kind`` is
the remainder's class in the tree's own words; ``reason``
is what stands there and why, likewise. The drift read
judges a remainder the way it judges a declaration: the
named file must stand in the tree, the records in effect
are named on a passing read, and a record whose file has
gone is a named stale finding — the register and the
files agree, or the read says where they do not. A
remainder records a workflow the generator does not
manage, so it never enters the render: it is the
register's account of the hand-owned remainder, not an
instruction to generation.

The declaration is the fix, in the neighbouring form of
the tree's other harness declarations: the consumer
records its deviations in ``design/ci-deviations.toml``
(authored data in ``design/``, the doc drift guard's
``design/drift.toml`` dialect), one entry per deviation:

    [[deviation]]
    job = "floor-check"
    action = "removed"
    reason = "the floor check runs in this tree's own
    workflow, beside the toolchain it floors"

``job`` is the generated job's key; ``action`` is
``removed`` (the render emits the job, the installed file
does not carry it) or ``added`` (the installed file
carries a job the render does not emit); ``reason`` is
what deviates and why, in the consumer's own words;
``file`` names the generated workflow the deviation
stands in and defaults to the checks workflow. Every
entry names one job, one action, and its reason — a
blanket ignore is not expressible in the shape, because
an unnamed deviation is exactly the silent loss this
mechanism exists to end.

The check judges each workflow against the render *as
deviated*: the fresh render's job blocks, minus the
declared-removed jobs, against the installed file's job
blocks, minus the declared-added jobs — block for block,
the blank lines between blocks unjudged (they are
separators, not content). Drift is what differs from the
declared state, not from the undeviated render, and
where the comparison still fails the read names the jobs
the difference stands in, where the block split
localizes it. Declarations in effect are named on the
passing read, with their reasons.

A declaration that stops matching its record is itself a
named finding, and the read fails on it — declarations
rot visibly, never silently:

- a ``removed`` job the fresh render no longer emits
  (the surface that earned it left the tree);
- a ``removed`` job that stands in the installed file
  (the declared deviation is not in effect);
- an ``added`` job the render now emits (the generator
  took the job over; the declaration's premise died);
- an ``added`` job absent from the installed file;
- a declaration naming a generated file that does not
  stand under the tree.

A declaration file that stands but cannot be read — an
unparseable file, an entry missing its job, action or
reason, an unknown action, file or key, a duplicate
entry for one job — is a problem in plain words, and the
check refuses on it: a broken declaration is reported,
never silently defaulted past, the rule every
``setup ci`` declaration read keeps.

The block machinery reads the generator's own text shape
(core emits the workflows as text and parses no YAML):
the head is everything through the ``jobs:`` line; each
job's block runs from its key line to the next entry at
the jobs indent, and the comment blocks standing where
no job stands are entries of their own.

The render side stands here too (issue #1412): the
workflows regeneration — the path ``setup verify``, the
commit-time hook and the merge resolver all dispatch —
holds a tree to the render *as deviated*, the fresh
generation with its declared deviations applied, and
writes that render rather than the undeviated pair: a
declared-removed job is absent from what regeneration
writes (restoring it silently was the loss this
mechanism exists to end), and a declared-added job's
block is carried over from the installed file, standing
after the generated jobs in the order the file carries
them. A declaration whose premise has died — a removed
job the render no longer emits, an added job the render
now emits, an added job the installed file does not
carry for the render to preserve — fails the
regeneration in the same named stale form the drift
read uses, before anything is written.
"""
from __future__ import annotations
from .entries import (
    ACTIONS,  # noqa: F401
    DECLARATIONS_REL,  # noqa: F401
    DEFAULT_FILE,  # noqa: F401
    Deviation,  # noqa: F401
    SWEEP_WORKFLOW_REL,  # noqa: F401
    WORKFLOW_REL,  # noqa: F401
    WORKFLOW_RELS,  # noqa: F401
    read_deviations,  # noqa: F401
)
from .judge import (
    FileJudgement,  # noqa: F401
    judge_workflow,  # noqa: F401
)
from .remainders import (
    Remainder,  # noqa: F401
    judge_remainders,  # noqa: F401
    read_remainders,  # noqa: F401
)
from .render import (
    deviated_render,  # noqa: F401
    unchecked_deviations,  # noqa: F401
)
