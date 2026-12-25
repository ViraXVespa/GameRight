import base64
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock
from gameright.core import definitions, found, mcp, statusgauges, statuspacket, statustool






NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)


T0 = "2026-01-10T00:00:00Z"


REMOTE_SHA = "f" * 40


ROADMAP = """\
milestones:
  M1: Core

items:
  - id: a
    title: A
    milestone: M1
    status: done
  - id: b
    title: B
    milestone: M1
    status: done
  - id: c
    title: C
    milestone: M1
    status: planned
"""


BADGE_AGREE = json.dumps(
    {
        "schemaVersion": 1, "label": "roadmap",
        "message": "2 of 3 done · 67%", "color": "orange",
    }
)


BADGE_DIVERGED = json.dumps(
    {
        "schemaVersion": 1, "label": "roadmap",
        "message": "1 of 3 done · 33%", "color": "red",
    }
)


BLOB_SHA = "1a8e1eddb5137ffb4aaf0c8d5918e7e929dc82c1"


BADGE_SHA = "2b8e1eddb5137ffb4aaf0c8d5918e7e929dc82c2"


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


def blob(text, sha):
    raw = text.encode("utf-8")
    return {
        "sha": sha, "size": len(raw),
        "content": base64.b64encode(raw).decode("ascii"),
    }


class FakeGh:
    """The seams' fixture: list reads by repo (a repo mapped
    to None answers None, as a failed read does) plus the
    `gh api` calls the roadmap, badge and remote-head reads
    make — answers per URL path from ``api``; a path outside
    the map answers None, as a failed gh call does."""

    def __init__(self, issues=None, prs=None, api=None):
        self.issues = issues or {}
        self.prs = prs or {}
        self.api = api or {}

    def __call__(self, *args):
        if args[0] == "api":
            if args[1] not in self.api:
                return None
            return json.dumps(self.api[args[1]])
        verb = args[0]
        repo = args[args.index("--repo") + 1]
        data = (self.issues if verb == "issue" else self.prs).get(repo, [])
        if data is None:
            return None
        return json.dumps(data)


def github_api(badge=BADGE_AGREE, repo="acme/widgets", remote=REMOTE_SHA):
    """The api fixture map for one repo: its roadmap and
    badge on the default branch, and the branch's head."""
    api = {
        f"repos/{repo}": {"default_branch": "main"},
        f"repos/{repo}/contents/design/roadmap.yaml": blob(ROADMAP, BLOB_SHA),
        f"repos/{repo}/commits/main": {"sha": remote},
    }
    if badge is not None:
        api[f"repos/{repo}/contents/roadmap-badge.json"] = blob(
            badge, BADGE_SHA
        )
        api[f"repos/{repo}/contents"] = [
            {"name": "roadmap-badge.json", "type": "file"},
            {"name": "design", "type": "dir"},
        ]
    else:
        api[f"repos/{repo}/contents"] = [
            {"name": "design", "type": "dir"},
        ]
    return api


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
        mock.patch.object(statusgauges.ghseam, "_gh_on_path", lambda: True),
        mock.patch.object(statustool, "_pypi_read", _current_published),
    )


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def make_git_checkout(root, name="co"):
    """A real one-commit git checkout under the tree; its
    HEAD sha is the test's local head."""
    path = root / name
    path.mkdir(parents=True)

    def git(*args):
        return subprocess.run(
            ["git", "-C", str(path), *args],
            check=True, capture_output=True, text=True,
        )

    git("init", "-q")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "Test")
    (path / "file.txt").write_text("x\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "one")
    return path, git("rev-parse", "HEAD").stdout.strip()


GITHUB_CONFIG = "read: github\nrepos:\n  - acme/widgets\n"


REPORT_CONFIG = """\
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


REPORT_CHECKPOINT = """\
# Driver checkpoint

## Active Work (machine-lifted — gameright status report)
- widgets - Wiring the status report
"""
