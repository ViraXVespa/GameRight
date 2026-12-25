"""``gameright status packet`` tests (issue #148): packet shape,
watermark discipline, requester profiles, output modes, the
roadmap summary read, and degradation honesty.

Every GitHub read is fixture output injected by patching the
module's gh seams (_gh / _gh_on_path) — the patch-the-seam
precedent from the roadmap drift read's tests — so no test ever
touches the network. Windows are pinned by passing build_packet
an explicit run instant.
"""
import base64
import json
import re
import subprocess
import sys
import tempfile
from gameright.core.doclayout import tree_path
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.statuspacket import (
    build_packet, roadmap_item_states, roadmap_summary,
)






T0 = "2026-01-10T00:00:00Z"  # the seeded watermark


NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)


NOW_ISO = "2026-01-16T12:00:00Z"


LATER = datetime(2026, 1, 17, 12, 0, 0, tzinfo=timezone.utc)


def issue(number, state="OPEN", created="2026-01-01T00:00:00Z", closed=None):
    return {
        "number": number,
        "title": f"Issue {number}",
        "state": state,
        "createdAt": created,
        "closedAt": closed,
    }


def pr(number, state="OPEN", created="2026-01-01T00:00:00Z", merged=None):
    return {
        "number": number,
        "title": f"PR {number}",
        "state": state,
        "createdAt": created,
        "mergedAt": merged,
    }


WIDGET_ISSUES = [
    issue(1),
    issue(2, created="2026-01-12T00:00:00Z"),
    issue(3, state="CLOSED", created="2026-01-02T00:00:00Z",
          closed="2026-01-13T00:00:00Z"),
    issue(4, state="CLOSED", created="2025-12-01T00:00:00Z",
          closed="2026-01-05T00:00:00Z"),
    issue(5, created="2025-12-20T00:00:00Z"),
]


WIDGET_PRS = [
    pr(10, state="MERGED", merged="2026-01-14T00:00:00Z"),
    pr(11, created="2026-01-03T00:00:00Z"),
    pr(12, state="CLOSED", merged="2025-12-30T00:00:00Z"),
    pr(13, created="2026-01-15T00:00:00Z"),
]


class FakeGh:
    """Fixture `gh`: answers per (verb, repo); a repo in ``fail``
    answers None, as a failed gh call does. Any other verb raises."""

    def __init__(self, issues=None, prs=None, fail=()):
        self.issues = issues or {}
        self.prs = prs or {}
        self.fail = set(fail)
        self.calls = []

    def __call__(self, *args):
        self.calls.append(args)
        verb = args[0]
        repo = args[args.index("--repo") + 1]
        if (verb, repo) in self.fail:
            return None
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


def seed_state(root, marks):
    path = tree_path(root, "design/status-watermarks.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "watermarks": marks}), encoding="utf-8")


def read_state(root):
    path = tree_path(root, "design/status-watermarks.json")
    return json.loads(path.read_text(encoding="utf-8"))["watermarks"]


def _current_published(dist):
    """The PyPI seam's fixture (issue #566): the running build
    is the current published release, so packet builds in this
    suite never touch the network and the tool section's state
    is deterministic."""
    return {
        "latest": statustool.__version__,
        "versions": [statustool.__version__],
    }


def run_packet(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    with mock.patch.object(found, "_gh", gh), mock.patch.object(
        statuspacket.ghseam, "_gh_on_path", lambda: True
    ), mock.patch.object(statustool, "_pypi_read", _current_published):
        return build_packet(root, **kwargs)


ROADMAP_SOURCE = """\
mode: pillars
start: 2026-01-01
deadline: 2026-01-31

pillars:
  P1: The harness
  P2:
    title: Reach and discovery
    stretch: true

items:
  - id: a-piece
    title: A piece
    pillar: P1
    status: done
  - id: b-piece
    title: B piece
    pillar: P1
    status: in-progress
  - id: c-piece
    title: C piece
    pillar: P2
    status: planned
  - id: pen-piece
    title: Pen piece
    status: done
"""


DERIVE_ROADMAP_SOURCE = """\
milestones:
  M1: Core

items:
  - id: landed-piece
    title: Landed piece
    milestone: M1
    issue: 11
    status: planned
  - id: half-piece
    title: Half piece
    milestone: M1
    issue: 12, 13
    status: planned
  - id: open-piece
    title: Open piece
    milestone: M1
    issue: 14
    status: done
  - id: hand-piece
    title: Hand piece
    milestone: M1
    manual: kept by hand — this fixture's board does not track it
    status: in-progress
  - id: pen-piece
    title: Pen piece
    issue: 15
    status: planned
"""


DERIVE_STATES = {
    11: "CLOSED", 12: "CLOSED", 13: "OPEN", 14: "OPEN", 15: "CLOSED",
}


def _git(repo, *args):
    """One git command in a fixture repo, identity supplied per
    command (-c flags) so no global or repo config is touched."""
    return subprocess.run(
        [
            "git", "-C", str(repo),
            "-c", "user.name=Packet Tests",
            "-c", "user.email=packet-tests@example.invalid",
            *args,
        ],
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def make_git_checkout(base, roadmap_text=ROADMAP_SOURCE):
    """A real git repo under ``base`` with the roadmap committed
    on branch main; returns (repo, head short sha)."""
    repo = base / "gitcheckout"
    (repo / "design").mkdir(parents=True)
    _git(repo, "init", "-b", "main")
    (tree_path(repo, "design/roadmap.yaml")).write_text(
        roadmap_text, encoding="utf-8"
    )
    _git(repo, "add", "design/roadmap.yaml")
    _git(repo, "commit", "-m", "roadmap")
    return repo, _git(repo, "rev-parse", "--short", "HEAD")






















CONFIG = """\
mode: rolling
repos:
  - acme/default-pool

requesters:
  hub:
    mode: archive
    repos:
      - acme/widgets
"""

from statuspacketghkit import *  # noqa: F401,F403
from statuspacketaxiskit import *  # noqa: F401,F403

from statuspacketghkit import read_stamps, list_calls  # noqa: F401
from statuspacketaxiskit import _blob, _DB_ROUTES, _DB_CODEMAP, _DB_ROADMAP, _DB_READ_AT, _db_issue, _db_pr, _db_success_records  # noqa: F401
