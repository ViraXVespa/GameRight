"""``gameright status claims-sweep`` and ``gameright
status claims-event``: the acting half of the claims
surface (issue #837).

The claims family shipped its reading half (the
ledger, ``statusclaims``) and its single-act half
(``status claim``, which posts one claim or release
block and its labels together, verified by re-read).
What stood missing is the board-side half
DepthDriver's local ``tools/claims.py`` placeholder
carries today: a handler and a sweep that react to
claim events — a claim posted, a claim gone stale, a
collision forming — and perform the board acts, so a
claim posted by hand, or left standing past its
window, is reconciled by machinery instead of by
whoever notices first. This module is that half, in
coupled form: two commands an adopter wires into its
own board automation (``setup ci`` generates the
workflow for a tree carrying the sweep's settings
file, ``.github/claims-sweep.yml``), judging every
act through the ledger itself — the same read the
shipped checks verify, so the sweep can never
disagree with the gate about what an issue needs.

**The sweep** (``claims-sweep``, the scheduled pass)
walks the repo's open issues, plus the claim labels'
standing sets in any state, and performs three acts:

- **label reconciliation** — the ``claimed`` label
  and its ``active`` companion (issue #1184) stand
  exactly where a live claim stands, as a pair:
  either applied where a live claim stands without
  it (a hand-posted claim's missing half), either
  removed where it stands with no live claim — a
  lapsed or released hold, an issue carrying no
  claim at all, and a closed issue still wearing
  one, the fossil the ledger cannot see because it
  reads open issues;
- **lapse naming** — a claim the ledger reads
  lapsed, on an issue no live claim holds, gets its
  pool return named on the issue: one comment per
  hold, naming the holder, the scope, the last
  activity, and the hold's referencing PRs as the
  continuation point. The label comes off in the
  same pass;
- **collision naming** — an issue the ledger reads
  in collision gets the collision named on the
  issue, both claimants named and the first claim
  standing (§3), once per formation. When a named
  collision no longer stands, the naming lifts
  silently — no comment answers it (issue #1369):
  the resolution is the ledger's own re-read (the
  release block, the standing claim), and a comment
  restating it is the echo the comment-traffic audit
  cut. A changed pair is a new formation and is
  named again.

**The event handler** (``claims-event``) is the
sweep's per-issue pass aimed by one event — the
placeholder's ``event`` mode, in this grammar. It
reads the event payload the runner hands it
(``GITHUB_EVENT_PATH`` / ``GITHUB_EVENT_NAME``) and
acts only on events that can change claim state: a
well-formed ``/claim`` block posted (the label pair
ensured, a collision the posting forms named in the
same handling), a well-formed ``/release`` block
posted (the pair reconciled), an issue closed (the
labels removed if either stands). Everything else
— a plain comment, a malformed block, a bot's
comment, a comment on a pull request, an unhandled
event — performs no act, and the run's outcome says
why. The evaluation an event reaches is the sweep's
own, so event and sweep never disagree.

**State and the activity doctrine.** State lives on
the board: the labels, and small hidden markers
inside the sweep's own comments
(``gr-claims-sweep:`` — the mark the claims readers
define at ``statusactive.SWEEP_MARK``). Only the
sweep's own (bot) comments count as its state: a
quoted marker in a person's comment is prose, not
state, and a label standing without the ledger's
live claim under it is reconciled whoever applied
it — the labels are a cache of the ledger's read,
and the cache is the sweep's to correct. The marked
comments themselves stand outside the ledger's
activity computation (the readers say why: a lapse
note counted as activity would revive the hold it
names), so a repeat pass over an unchanged board
changes nothing, and a ``--dry-run`` pass changes
nothing at all.

**Settings and modes.** ``.github/claims-sweep.yml``
is the opt-in, as ``.github/pr-sweep.yml`` is the PR
sweep's: a flat ``key: value`` file whose honoured
keys are ``label`` (default ``claimed``, the
protocol's label the claim act creates and applies)
and ``active_label`` (default ``active``, the
protocol's companion label the claim act creates
and applies beside it, issue #1184);
a tree without the file sweeps under the defaults,
and a malformed file is a plain-words refusal — the
sweep judges nothing under settings it cannot read.
A repo whose claims mode is ``off`` (#680) is named
off and nothing is swept there: the mode governs the
house's tooling, and the sweep is tooling. The
commands read and act through the claims client
(``ClaimsClient``), composed over the ledger home
(``found.GhLedger``, issue #2994) — the one place
that takes the run's token from the environment
(``GITHUB_TOKEN``, else ``GH_TOKEN``); the repo is
``--repo`` or ``GITHUB_REPOSITORY``.

**The assignment form (issue #1460).** On a board
whose declared claims form is ``assignment``, the
sweep reconciles the assignment field against the
domain layer's standing claims instead: the assignment
stands exactly where a live derived hold stands (set
where a standing hold lacks it, cleared where no live
hold stands — the lapse residue, the unrecorded
hand-set assignment, the closed issue's fossil), the retired ``claimed``/``active`` pair comes
off wherever it stands, and no comment is ever posted
— lapse and collision naming retire on that form, and
the ledger's lines are the record. The event handler
reacts to ``assigned`` / ``unassigned`` / ``closed``
issue events and reads no comment grammar. A sweep
whose claims read cannot be read refuses by name before
any act: it never reconciles blind.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status claims-sweep`` and ``status claims-event``
are **writes** — they post comments and reconcile
labels on the repo they sweep.
"""
from __future__ import annotations
from .commands import (
    claims_event,  # noqa: F401
    claims_sweep,  # noqa: F401
)
from .config import (
    CONFIG_REL,  # noqa: F401
    DEFAULTS,  # noqa: F401
    MARK,  # noqa: F401
    TIME_FMT,  # noqa: F401
    is_bot,  # noqa: F401
    load_config,  # noqa: F401
    marker,  # noqa: F401
    parse_config,  # noqa: F401
)
from .client import ClaimsClient  # noqa: F401
from .sweep import ClaimsSweep  # noqa: F401
