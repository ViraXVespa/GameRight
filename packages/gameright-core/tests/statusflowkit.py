import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.statusflow import build_generate, build_populate






T0 = "2026-01-10T00:00:00Z"  # the seeded watermark


NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)


FINISH = NOW + timedelta(minutes=5)


FINISH_ISO = "2026-01-16T12:05:00Z"


LATER = datetime(2026, 1, 17, 12, 0, 0, tzinfo=timezone.utc)


LATER_FINISH = LATER + timedelta(minutes=3)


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

## Stall check
Nothing stalled.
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


def _current_published(dist):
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


def flow_tree(config=CONFIG, checkpoint=CHECKPOINT):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    files = {
        "design/status.yaml": config,
        "checkout/design/roadmap.yaml": ROADMAP,
    }
    if checkpoint is not None:
        files["checkpoint.md"] = checkpoint
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    seed_state(
        root,
        {"hub": {"acme/widgets": T0}},
        {"hub": {"acme/widgets": {"done": 1, "total": 2, "percent": 50}}},
    )
    return tmp, root


def seed_state(root, marks, roadmaps=None):
    state = {"version": 2, "watermarks": marks}
    if roadmaps is not None:
        state["roadmaps"] = roadmaps
    path = root / "design" / "status-watermarks.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state), encoding="utf-8")


def read_state(root):
    path = root / "design" / "status-watermarks.json"
    return json.loads(path.read_text(encoding="utf-8"))


def run_populate(root, gh, finish=FINISH, **kwargs):
    kwargs.setdefault("now", NOW)
    kwargs.setdefault("requester", "hub")
    gh_patch, path_patch, pypi_patch = patched(gh)
    finish_patch = mock.patch.object(
        statuspacket.clocks, "_read_finish", lambda now: finish
    )
    with gh_patch, path_patch, pypi_patch, finish_patch:
        return build_populate(root, **kwargs)


def run_generate(root, **kwargs):
    kwargs.setdefault("requester", "hub")
    return build_generate(root, **kwargs)
