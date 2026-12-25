import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock
from gameright.core import definitions, found, mcp, statusactive, statuspacket, statustool
from gameright.core.statusactive import (
    compute_section,
    live_claim,
    parse_claim,
    run_active_check,
)






NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)


def claim_body(agent="HQ (house desk)", date="2026-01-16", row="core"):
    return (
        f"/claim\nAgent: {agent}\n"
        f"Row: {row} — batch: solo\nDate: {date}\n"
    )


def comment(body, created, author="ViraXVespa"):
    return {
        "author": {"login": author},
        "body": body,
        "createdAt": created,
    }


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


class FakeGh:
    """The seams' fixture: issues and PRs by repo for the
    packet's reads, and comment-carrying open issues for the
    claims read (known by its --json field list)."""

    def __init__(self, issues=None, prs=None, comments=None):
        self.issues = issues or {}
        self.prs = prs or {}
        self.comments = comments or {}

    def __call__(self, *args):
        verb = args[0]
        repo = args[args.index("--repo") + 1]
        fields = args[args.index("--json") + 1] if "--json" in args else ""
        if verb == "issue" and "comments" in fields:
            data = self.comments.get(repo, [])
        elif verb == "issue":
            data = self.issues.get(repo, [])
        else:
            data = self.prs.get(repo, [])
        return json.dumps(data)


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


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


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
  - acme/gadgets
requesters:
  hub:
    repos:
      - acme/widgets
      - acme/gadgets
    checkpoint: checkpoint.md
"""


def check_tree(config=CONFIG, checkpoint=CHECKPOINT):
    files = {"design/status.yaml": config}
    if checkpoint is not None:
        files["checkpoint.md"] = checkpoint
    return make_tree(files)


def run_check(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    kwargs.setdefault("requester", "hub")
    gh_patch, path_patch, pypi_patch = patched(gh)
    with gh_patch, path_patch, pypi_patch:
        return run_active_check(root, **kwargs)


def board(repo, open_prs=0, claims=(), problem=""):
    return {
        "repo": repo,
        "open_prs": open_prs,
        "live_claims": list(claims) if claims is not None else None,
        "problem": problem,
    }


LIVE_CLAIM = {
    "issue": 7, "agent": "HQ", "date": "2026-01-16",
    "claimed_at": "2026-01-16T09:00:00Z",
    "last_activity": "2026-01-16T09:00:00Z",
}
