"""The roadmap gauges, cross-checked at read time
(incorporation step 5, issue #511).

Two surfaces publish a repo's roadmap progress, and until
this check nothing reconciled them. The status packet
recomputes its figures in every run from the roadmap
source it reads — in github mode from the default branch,
with cited items' states derived from the run's own live
issue read. The badge — ``roadmap-badge.json``, the
shields.io endpoint the repo's front door displays — is a
committed copy, rendered by ``gameright doc roadmap
render`` from the source's stored states whenever someone
last ran the render. A closure moves the packet's figures
the moment it lands; the badge moves only when a re-render
is committed, and the owed re-render was carried as a
prose note, if it was carried at all. The pair derived
separately and diverged silently: measured on 2026-12-13,
before this check existed, DepthDriver's packet read 89
of 127 against its badge's 88 of 127, and WhatDwellsBelow's
15 of 50 against 14 of 50.

The cross-check is recompute-at-read: in the same run
that computes the packet's figures, the check reads the
committed badge through the same transport the roadmap
was read through (the GitHub contents API in github
mode, the configured checkout in checkout mode) and
compares the same quantity both surfaces count — the
counted items' done and total, which the packet's
summary mirrors from the roadmap model and the badge
counts by construction. Agreement is stated; a
divergence is **named on the packet's face** with both
figures and each surface's provenance, so the stale copy
is visible in the surface that reports progress, not
discovered by a reader comparing two pages. Where the
badge cannot be read in the same run — no badge is
committed on the surface the roadmap was read from, or
the read fails — the repo's gauge verdict is
``unmeasured`` with the reason named: no badge figure is
carried, and a stale figure is never presented as
current. A repo whose board could not be read is
``unverified``; a repo carrying no roadmap section has
nothing to gauge (``no-roadmap``).

The second gate is read-path honesty. The packet config
names local checkouts (``checkouts:`` in
design/status.yaml); under github read mode an entry is
dormant — the packet said so — but dormancy was silent
about the path itself: the hub's config names three
checkouts that do not exist on this machine, and nothing
said so until someone fell back to a local read and found
the path missing. The check names every configured
checkout's state on the packet's face, whatever the read
mode: ``missing`` (not a directory), ``unversioned`` (no
``.git`` — how far behind it stands cannot be measured),
``current`` (its HEAD is the default branch's head),
``behind`` (an ancestor of it, with the commit count),
``ahead`` (carrying commits the branch does not),
``diverged`` (both), or ``unmeasured`` (the comparison
could not be made — the remote head unread, the compare
unanswered — with the reason named). Behind-ness is
measured, never inferred from the HEAD sha alone: the
checkout's HEAD and the default branch's head are read
in the same run, and GitHub's compare counts the commits
between them.

Per repo the gauge verdict is ``agree``, ``diverged``,
``unmeasured``, ``no-roadmap`` or ``unverified``. The
section's state is ``diverged`` when any gauge diverges,
``partial`` when nothing diverged but a board went
unread, ``flagged`` when unmeasured gauges or named
read paths stand and nothing diverged, and ``sound``
otherwise. The check runs inside ``status report``'s code
path — the packet build computes the section after the
report's input validation — and standalone as
``gameright status gauges-check``, which reads the same
surfaces, writes nothing, moves no watermark (the state
file is never opened), and exits non-zero on a divergence
or on a board it could not read. A named read path or an
unmeasured gauge is a flag, not a failure: the gate's
failure mode was silence, and the check eliminates it by
construction — what it finds, it prints.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status gauges-check`` is a **read** — it writes nothing
and moves no watermark.
"""
from __future__ import annotations
from .badge import (
    BADGE_REL,  # noqa: F401
    gauge_entry,  # noqa: F401
    parse_badge,  # noqa: F401
)
from .check import (
    gauges_check,  # noqa: F401
    run_gauges_check,  # noqa: F401
)
from .checkout import (
    _remote_head,  # noqa: F401
    checkout_state,  # noqa: F401
)
from .lines import section_lines  # noqa: F401
from .section import (
    PROVENANCE,  # noqa: F401
    compute_section,  # noqa: F401
    section_for_packet,  # noqa: F401
)
