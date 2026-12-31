"""``gameright status pr-sweep``: the scheduled
PR-verification sweep (issue #838).

The sweep is the in-repo, Actions-native successor to
DepthDriver's local ``tools/pr_sweep.py`` — one of the
ten placeholders the homebrew census (2026-12-16)
stated: the function is harness-domain, so it
ships here in coupled form, the command plus the
generated workflow that runs it (``setup ci`` emits
``.github/workflows/gameright-pr-sweep.yml`` for a tree
that carries the sweep's settings file,
``.github/pr-sweep.yml``). The design is the
placeholder's, carried over whole — its two legs and
its cure axis are proven behaviour, and this module
changes the carrier, not the judgement:

- PRIMARY — a non-draft head standing at zero check
  runs past the grace window cannot verify itself,
  whatever the cause: a suppression directive in a
  head commit's message suppresses every workflow run
  for the push, and the suppressed pull request still
  reads MERGEABLE/CLEAN while nothing verified it
  (the hazard is DepthDriver issue #2133). Zero runs
  past grace blocks regardless of cause.
- SECONDARY — the head commit's message carries a
  CI-suppression directive. The scan matches
  structurally: the directive forms are assembled at
  runtime from fragments, so the literal directive
  appears nowhere in this module, its tests, or any
  tree that carries the guard. This leg names why
  the runs are absent when the message is the cause.
- THE CURE AXIS (DepthDriver issue #2213) — head
  movement, read beside the block: a non-draft pull
  request that is conflicted (or at zero check runs
  past the same grace, or judged settled-red under
  the union verdict) AND whose head commit is older
  than the cure window is named cure-ready — a
  comment puts the head's last movement time on its
  face and the cure label marks the branch for a cure
  worker. The sweep states and dispatches
  nothing itself; dispatching the cure is the desks'
  act. The naming lifts when the head moves or the
  stall otherwise clears. The settled-red trigger is
  issue #1009's stated form: a red head in motion is
  the merge gate's business, but a red head standing
  unmoved past the cure window is a stall — the merge
  gate is passive and speaks only at a merge attempt,
  so a standing red nobody is disposing was no one's
  chartered speech until the cure axis named it.

A finding posts a named block comment on the PR and
applies the block label, which merge discipline
treats as a hard stop. The block is lifted only when
a later head's check runs judge settled and green.
State lives on the PR itself: the labels and small
hidden markers inside the sweep's own comments, so
nothing else needs storing, and a repeat pass over
an unchanged head changes nothing. Only the sweep's
own (bot) comments count as state: a quoted marker
in a person's comment is prose, not state, and a
label standing without the sweep's comment under it
is a person's act, never the sweep's to lift. The
doctrine is the watcher's own (issue #654):
reconcile where the machinery can — the lifts are
the reconciliation — and flag only valid issues: a
head still inside its grace, a draft, a run merely
in flight, none of these is a finding.

The verification read is the union verdict, the same
judge ``status pr-verify`` derives from (issue
#865): the sweep fetches the head's whole check-run
read — every run, never the endpoint's
latest-per-name collapse, which would hide a set-
aside run before the judge could see it — and judges
it per check suite, a settled failure dominating a
disagreeing green. Zero runs is zero judged runs,
and a contested head is never read as green: beside
a standing block it holds the block — a failure is a
flag, an unsettled judged run a wait — and the block
lifts only on the settled-green verdict. A red head
with no block standing is no finding of the sweep's
*block*: red is the merge gate's business, and the
block names only what cannot verify itself. The cure
axis reads the same red head differently (issue
#1009): unmoved past the cure window, it is a stall,
and the cure naming — no block, no merge stop — puts
the standing failures on its face for a cure worker.

The sweep runs on a schedule and on manual dispatch —
triggers no commit message can suppress — and reads
the open pull requests through the ledger home
(``found.GhLedger``, issue #2994), the one place that
takes the run's token from the environment
(``GITHUB_TOKEN``, else ``GH_TOKEN``) and reads and
acts through the GitHub API. It never checks out or
runs code from a pull request.
Its settings stand in the tree it runs in:
``.github/pr-sweep.yml`` under ``--root`` (default:
the working directory's tree), a flat ``key: value``
file; a tree without the file sweeps under the
defaults the placeholder proved. A malformed settings
file is a plain-words refusal — the sweep judges
nothing under settings it cannot read.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status pr-sweep`` is a **write** — it posts comments
and applies labels to the repo it sweeps.
"""
from __future__ import annotations
from .command import pr_sweep  # noqa: F401
from .config import (
    CONFIG_REL,  # noqa: F401
    DEFAULTS,  # noqa: F401
    MARK,  # noqa: F401
    MARKER,  # noqa: F401
    TIME_FMT,  # noqa: F401
    age_words,  # noqa: F401
    carries_directive,  # noqa: F401
    directive_forms,  # noqa: F401
    fmt_time,  # noqa: F401
    is_bot,  # noqa: F401
    load_config,  # noqa: F401
    marker,  # noqa: F401
    parse_config,  # noqa: F401
    parse_time,  # noqa: F401
    read_marker,  # noqa: F401
)
from .sweep import PrSweep  # noqa: F401
