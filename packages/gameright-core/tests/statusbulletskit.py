import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, found, mcp, statuspacket, statustool






T0 = "2026-01-10T00:00:00Z"  # the seeded watermark


T1 = "2026-01-16T12:00:00Z"  # the packet run's instant


NOW2 = datetime(2026, 1, 20, 12, 0, 0, tzinfo=timezone.utc)


ROADMAP = """\
mode: milestones
milestones:
  M1: First leg

items:
  - id: a
    title: A
    milestone: M1
    status: done
  - id: b
    title: B
    milestone: M1
    status: planned
"""


CONFIG = """\
mode: rolling
read: checkout
repos:
  - acme/widgets
requesters:
  hub:
    repos:
      - acme/widgets
      - acme/gadgets
    checkpoint: checkpoint.md
    receipts:
      - receipts-widgets.md
      - receipts-other.md
checkouts:
  acme/widgets: checkout
"""


CHECKPOINT = """\
# Driver checkpoint

## Active Work (machine-lifted — gameright status report)
- widgets - Wiring the status report

## Completed Work (machine-lifted — gameright status bullets-gather)
- widgets - Landed the sprocket rework
- sprockets - Shipped the sprocket catalogue

## Stall check
Nothing stalled.
"""


RECEIPTS_WIDGETS = """\
The widgets desk shipped the sprocket rework — PR #31 merged
and issue #7 closed, both verified on the board.

A second widgets note: the gadget bridge held.
"""


RECEIPTS_OTHER = """\
The gadgets desk landed the polishing pass (PR #12 merged).

A note naming no watched repo at all.
"""


def packet_section(repo, since=T0, until=T1, baseline=False):
    return {
        "repo": repo,
        "read": "ok",
        "window": {"since": since, "until": until, "baseline": baseline},
        "issues": {
            "new": [{"number": 9, "title": "Issue 9"}],
            "closed": [{"number": 7, "title": "Issue 7"}],
            "new_count": 1,
            "closed_count": 1,
            "remaining_open": 3,
        },
        "prs": {
            "merged": [{"number": 31, "title": "PR 31"}],
            "open": [],
            "merged_count": 1,
            "open_count": 0,
        },
    }


def packet_text(sections, requester="hub", generated=T1):
    return json.dumps({
        "kind": statuspacket.PACKET_KIND,
        "version": statuspacket.PACKET_VERSION,
        "requester": requester,
        "mode": "rolling",
        "generated_at": generated,
        "clocks": {},
        "repos": sections,
    })


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def full_tree():
    return make_tree({
        "design/status.yaml": CONFIG,
        "design/status-watermarks.json": json.dumps(
            {"version": 2, "watermarks": {"hub": {
                "acme/widgets": T0, "acme/gadgets": T0}}}
        ),
        "status-packet.json": packet_text([
            packet_section("acme/widgets"),
            packet_section("acme/gadgets"),
        ]),
        "checkpoint.md": CHECKPOINT,
        "receipts-widgets.md": RECEIPTS_WIDGETS,
        "receipts-other.md": RECEIPTS_OTHER,
        "checkout/design/roadmap.yaml": ROADMAP,
    })
