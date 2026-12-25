"""``gameright status report``: Vira's status report, rendered.

One command stands where a hand assembly used to (issue #475).
It generates the status packet through the packet's own code
path — the watermarks advance exactly once, exactly as a packet
run's do — and renders her fixed template (the format's home is
the coordination tree's ``status-report-format.md``; this module
reproduces its shape) from three inputs only: the fresh packet,
the driver checkpoint's machine-lifted Active Work block, and
the one hand-written input, a bullets file naming each repo's
notable work for the period.

Every field is sourced, or the render refuses in plain words.
The checkpoint block is **lifted, never scraped**: only the
lines under its heading are read, in the shape the driver
writes them (``- <Repo> - <work>``), and a block that is absent,
empty or malformed stops the render before the packet is
generated, so a typo in an input never consumes a delta window.
The bullets file is per-repo sections (``## <Repo>`` over
``- <bullet>`` lines); a repo with no section renders no
bullets, the template's own rule. What only the run itself can
decide is refused after generation, and says so: a repo whose
read failed, a repo carrying no roadmap section, a clock the
packet could only name as absent, and a Roadmap Progress delta
whose prior figure was never recorded — that last refusal is
self-healing, because the run that hits it records the current
figure, and the next report carries the delta.

The block itself is cross-checked against the boards the
packet read (issue #493, ``gameright.core.statusactive``):
every stream the block names must have live work — an open
PR, or an open issue carrying a live §3 claim — and every
stream with live work must be named. The verdicts are
structured into the packet's ``active_work`` section, and
any mismatch prints as plain-words lines in the rendered
Active Work area; the render stands either way, because the
report is the surface the finding belongs on. The standalone
gate is ``gameright status active-check``.

The checkpoint's next steps are gated the same way (issue
#505, ``gameright.core.statusmechanism``): every mechanism a
step names is resolved against its substrate — the boards,
or the substrate command the config declares for its kind —
and the verdicts are structured into the packet's
``mechanisms`` section, their plain-words lines printed in
the same Active Work area. A mechanism-less step is a
defect (R6), and a named mechanism the check cannot verify
is printed as unverified, never carried as standing. The
standalone gate is ``gameright status mechanism-check``.

The boards' claims are ledgered the same way (issue #508,
``gameright.core.statusclaims``): every contributor-
protocol §3 claim on the watched boards is parsed in the
full grammar and judged — who holds what, since when,
lapse computed over the protocol's 2 hours — and the
verdicts are structured into the packet's ``claims``
section, their plain-words lines printed in the same
Active Work area. No issue may stand under two live
claims: a collision is printed there, with both claimants;
a lapsed claim is flagged, never a failure. The standalone
gate is ``gameright status claims-check``.

The roadmap gauges are cross-checked the same way (issue
#511, ``gameright.core.statusgauges``): each repo's
committed badge is read through the same transport in the
same run and compared against the packet's recomputed
figures, and every configured checkout's state is measured
and named — the verdicts are structured into the packet's
``gauges`` section, their plain-words lines printed in the
same Active Work area. A divergence is printed there, with
both figures; a named read path or an unmeasured gauge is
a flag, never a failure. The standalone gate is
``gameright status gauges-check``.

The By Door section renders from the packet's door axis
(issue #1228's build, consumed by issue #1331's): one line
per door the axis carries for a repo, in the packet's
order, in the template's fields, then the axis's
unaddressed line. A repo whose section carries no axis —
its map was not read, and the packet's notes name why —
prints its Unaddressed line alone, sourced from the
section's own totals.

MCP classification (see ``gameright.core.mcp.ACCESS``): a report
run is a **write** — it generates the packet, which writes the
packet file and moves the requester's watermarks.
"""
from __future__ import annotations
from .build import (
    _resolve,  # noqa: F401
    build_report,  # noqa: F401
    report,  # noqa: F401
)
from .parse import (
    parse_active_work,  # noqa: F401
    parse_bullets,  # noqa: F401
)
from .render import _render  # noqa: F401
