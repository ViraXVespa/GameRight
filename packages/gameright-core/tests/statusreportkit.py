import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock
from gameright.core import definitions, found, mcp, statuspacket, statusreport, statustool
from gameright.core.statuspacket import build_packet
from gameright.core.statusreport import build_report






T0 = "2026-01-10T00:00:00Z"  # the seeded watermark


NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)


def issue(number, state="OPEN", created="2026-01-01T00:00:00Z", closed=None):
    return {
        "number": number, "title": f"Issue {number}", "state": state,
        "createdAt": created, "closedAt": closed,
    }


def pr(number, state="OPEN", created="2026-01-01T00:00:00Z", merged=None):
    return {
        "number": number, "title": f"PR {number}", "state": state,
        "createdAt": created, "mergedAt": merged,
    }


WIDGET_ISSUES = [
    issue(1),
    issue(2, created="2026-01-12T00:00:00Z"),
    issue(3, state="CLOSED", created="2026-01-02T00:00:00Z",
          closed="2026-01-13T00:00:00Z"),
    issue(5, created="2025-12-20T00:00:00Z"),
]


WIDGET_PRS = [pr(10, state="MERGED", merged="2026-01-14T00:00:00Z")]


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


CHECKPOINT = """\
# Driver checkpoint

## Active Work (machine-lifted — gameright status report)
- widgets - Wiring the status report
- gadgets — Polishing the sprockets

## Stall check
Nothing stalled.
"""


BULLETS = """\
# Notable work

## widgets
- Shipped the thing
- Fixed the other thing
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
    deadlines:
      game release: 2026-01-20T00:00:00Z
    checkpoint: checkpoint.md
    bullets: bullets.md
checkouts:
  acme/widgets: checkout
"""


class FakeGh:
    def __init__(self, issues=None, prs=None):
        self.issues = issues or {}
        self.prs = prs or {}

    def __call__(self, *args):
        verb = args[0]
        repo = args[args.index("--repo") + 1]
        data = (self.issues if verb == "issue" else self.prs).get(repo, [])
        return json.dumps(data)


def clean_gh():
    return FakeGh(
        issues={"acme/widgets": WIDGET_ISSUES},
        prs={"acme/widgets": WIDGET_PRS},
    )


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def seed_state(root, marks, roadmaps=None, version=2):
    state = {"version": version, "watermarks": marks}
    if roadmaps is not None:
        state["roadmaps"] = roadmaps
    path = root / "design" / "status-watermarks.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state), encoding="utf-8")


def read_state(root):
    path = root / "design" / "status-watermarks.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _current_published(dist):
    """The PyPI seam's fixture (issue #566): the running build
    is the current published release, so packet builds in this
    suite never touch the network and the tool section's state
    is deterministic."""
    return {
        "latest": statustool.__version__,
        "versions": [statustool.__version__],
    }


def patched(gh):
    return (
        mock.patch.object(found, "_gh", gh),
        mock.patch.object(statuspacket.ghseam, "_gh_on_path", lambda: True),
        mock.patch.object(statustool, "_pypi_read", _current_published),
    )


def run_packet(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    gh_patch, path_patch, pypi_patch = patched(gh)
    with gh_patch, path_patch, pypi_patch:
        return build_packet(root, **kwargs)


def run_report(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    kwargs.setdefault("requester", "hub")
    gh_patch, path_patch, pypi_patch = patched(gh)
    with gh_patch, path_patch, pypi_patch:
        return build_report(root, **kwargs)


def report_tree(config=CONFIG, checkpoint=CHECKPOINT, bullets=BULLETS):
    files = {
        "design/status.yaml": config,
        "checkout/design/roadmap.yaml": ROADMAP,
    }
    if checkpoint is not None:
        files["checkpoint.md"] = checkpoint
    if bullets is not None:
        files["bullets.md"] = bullets
    return make_tree(files)


NOW_ISO = "2026-01-16T12:00:00Z"


GOLDEN = """\
Time Remaining Until Deadline: 84:00:00
Time Since Last Report: 156:00:00
gameright 0.3.9 — the current published release; no lag.

Active Work:
1 - widgets - Wiring the status report
2 - gadgets - Polishing the sprockets
Active Work check: widgets is named in the block, but no live work stands on its board (acme/widgets: 0 open PRs, 0 live claims) — the block names work the board does not show.
Active Work check: gadgets is named in the block, but no watched repo carries that name — the check cannot stand behind it.
Active Work check: the block and the boards disagree — the lines above name where.
Next-step check: the checkpoint names no next steps in the shape the check reads (a line opening 'Next step ... :'), so there is nothing for the check to stand behind — either the steps stand in another shape, or none stand.
Claims check: no claims stand on any watched board — the ledger is empty, as read.
Gauges check: widgets's gauge is UNMEASURED — the repo carries no committed roadmap-badge.json on the surface its roadmap was read from, so there is no second figure to reconcile against; no badge figure is carried for it.
Read paths: the configured checkout for widgets — checkout — is not a git checkout, so how far behind it stands cannot be measured; a checkout read from it would stand on an unversioned copy.
Gauges check: no gauge that could be read disagrees; the unmeasured gauges and read paths above are named, not carried silently.

Completed Work:
-- widgets --
New Issue - 1
Issues Closed - 1
Remaining Issues - 3
PRs Merged - 1
Roadmap Progress - 10%
~Notable Work~
- Shipped the thing
- Fixed the other thing

By Door:
-- widgets --
Unaddressed - Open 3 - New 1 - Closed 1 - PRs Merged 1 - PRs Open 0

Progress:
widgets - 50% - 1 of 2 items complete.
"""


def _counts(new=0, closed=0, open_=0, merged=0, open_prs=0):
    return {
        "new_issues": new, "closed_issues": closed,
        "open_issues": open_, "merged_prs": merged,
        "open_prs": open_prs,
    }


def _section(repo, doors=None):
    section = {
        "repo": repo, "read": "ok",
        "roadmap": {"percent": 50, "done": 1, "total": 2},
        "window": {},
        "issues": {"new_count": 4, "closed_count": 2,
                   "remaining_open": 9},
        "prs": {"merged_count": 3, "open_count": 1},
    }
    if doors is not None:
        section["doors"] = doors
    return section
