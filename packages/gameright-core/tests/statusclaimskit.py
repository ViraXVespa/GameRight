import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock
from gameright.core import definitions, found, mcp, statusclaims, statuspacket, statustool
from gameright.core.statusclaims import (
    compute_section,
    issue_ledger,
    parse_claim_record,
    run_claims_check,
)






NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)


AGENT_A = "Desk A (Marty, Muse for Vira) — account acme"


AGENT_B = "Desk B (Marty, Muse for Vira) — account acme"


def claim_body(agent=AGENT_A, row="core — batch: solo", date="2026-01-16"):
    return f"/claim\nAgent: {agent}\nRow: {row}\nDate: {date}\n"


def comment(body, at):
    return {"body": body, "createdAt": at}


def issue(number, state="OPEN", created="2026-01-01T00:00:00Z", closed=None):
    return {
        "number": number, "title": f"Issue {number}", "state": state,
        "createdAt": created, "closedAt": closed,
    }


def pr(number, title=None, body="", created="2026-01-01T00:00:00Z",
       updated=None, state="OPEN"):
    return {
        "number": number, "title": title or f"PR {number}",
        "body": body, "state": state, "createdAt": created,
        "updatedAt": updated or created,
    }


class FakeGh:
    """The seams' fixture, as in test_statusmechanism: list
    reads by repo — comment-carrying open issues known by the
    --json field list, plain issues, and PRs. A repo mapped
    to None answers the JSON null, as a failed read parses."""

    def __init__(self, issues=None, prs=None, comments=None):
        self.issues = issues or {}
        self.prs = prs or {}
        self.comments = comments or {}

    def __call__(self, *args):
        verb, action = args[0], args[1]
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


def board(repo, entries=(), problem=""):
    return {
        "repo": repo,
        "issues": list(entries) if problem == "" else None,
        "problem": problem,
    }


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
"""


def check_tree(config=CONFIG):
    return make_tree({"design/status.yaml": config})


def run_check(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    kwargs.setdefault("requester", "hub")
    gh_patch, path_patch, pypi_patch = patched(gh)
    with gh_patch, path_patch, pypi_patch:
        return run_claims_check(root, **kwargs)


ROADMAP = """\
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

## Program 1 — Widgets
Next step (live mechanism): the running worker advances PR #10 toward merge.

## Active Work (machine-lifted — gameright status report)
- widgets - Wiring the status report
"""


def report_tree():
    tmp, root = make_tree(
        {
            "design/status.yaml": REPORT_CONFIG,
            "checkout/design/roadmap.yaml": ROADMAP,
            "checkpoint.md": REPORT_CHECKPOINT,
        }
    )
    state = {
        "version": 2,
        "watermarks": {"hub": {"acme/widgets": "2026-01-15T12:00:00Z"}},
        "roadmaps": {
            "hub": {
                "acme/widgets": {"done": 1, "total": 2, "percent": 50}
            }
        },
    }
    (root / "design" / "status-watermarks.json").write_text(
        json.dumps(state), encoding="utf-8"
    )
    return tmp, root


MODE_CONFIG = """\
mode: rolling
read: checkout
repos:
  - acme/widgets
  - acme/gadgets
claims_mode:
  default: read
  acme/gadgets: off
requesters:
  hub:
    repos:
      - acme/widgets
      - acme/gadgets
"""


class RecordingGh(FakeGh):
    """FakeGh, recording every repo whose claim-carrying
    issue read was served — the witness that an off board
    is not read at all, not merely not judged."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.claim_reads = []

    def __call__(self, *args):
        fields = args[args.index("--json") + 1] if "--json" in args else ""
        if args[0] == "issue" and "comments" in fields:
            self.claim_reads.append(args[args.index("--repo") + 1])
        return super().__call__(*args)


def colliding_gh():
    return RecordingGh(
        comments={
            "acme/gadgets": [
                {
                    "number": 5,
                    "comments": [
                        comment(claim_body(AGENT_A),
                                "2026-01-16T10:00:00Z"),
                        comment(claim_body(AGENT_B),
                                "2026-01-16T11:00:00Z"),
                    ],
                }
            ]
        }
    )
