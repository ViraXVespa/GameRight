"""``gameright status bullets-gather``: the bullets' raw
material, gathered (issue #665).

The status report's one hand-written input is its bullets
file — each repo's Notable Work for the period. Everything
else the report prints is gathered by a tool from a named
source; the bullets alone were composed from the narrator's
memory of what crossed the desk, with no gather and no
provenance, so a figure in them could be right only by the
accident of a correction arriving before they were written.
This command is the gather the bullets were missing. It
assembles the period's raw material from the window's own
sources and prints a per-repo draft brief the hand then
edits into bullets:

- the **packet's lists** — the new, closed and merged lists
  of the packet the report will render from (the gather
  runs against that run's packet output, so the bullets and
  the counts share one read);
- the **receipts batches** the watch declares (``receipts:``
  in design/status.yaml — each desk's batch file, whose
  contents are that desk's receipts for the period by the
  channel's own accumulation discipline: a batch holds what
  gathered since the desk's last successful send);
- the **checkpoint's Completed Work block** — the driver
  checkpoint's machine-lifted completed-work record, lifted
  exactly as the report lifts its Active Work block, never
  scraped from the checkpoint's prose.

The window is the last packet run's: the per-repo windows
the packet itself recorded (its pre-advance watermark to
its run instant). The gather is **read-only over the
watermarks** — it generates no packet, writes no file and
moves no state, so two runs over one window return the
same brief, and a later packet run's window is exactly
what it would have been had the gather never run.

Every item in the brief carries its source — which list,
which batch, which block — because the discipline the
gather mechanizes is that **a bullet may only state what
the gather surfaced**: anything the narrator knows that
the gather did not surface is either added to the gather's
sources or left out; memory is not a source. A source that
cannot be read stands in the brief as a **named gap** —
never as an empty section presented as complete. A watch
that declares no receipts batches or no checkpoint simply
has no such source; the brief's header names the sources
that stood, so the absence is on its face either way.

The gather drafts; it does not write the bullets. The
bullets file stays the hand's, edited from the brief.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status bullets-gather`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations
from .brief import (
    build_brief,  # noqa: F401
    bullets_gather,  # noqa: F401
)
from .lines import brief_lines  # noqa: F401
from .parse import (
    parse_completed_work,  # noqa: F401
    parse_receipts,  # noqa: F401
)
