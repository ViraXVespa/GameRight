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

from statuspacketkit import *  # noqa: F401,F403
from statuspacketghkit import *  # noqa: F401,F403


AXIS_ROUTES = """\
version: 1
doors:
  core:
    file: docs/core.md
    read_when: the core system
    systems: [acme-core]
    jobs:
      changelog: docs/core.md
  status:
    file: docs/status.md
    read_when: status work
    jobs:
      packet: docs/status.md
      report: docs/status.md
doorless_systems: [root suite]
"""


AXIS_CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| acme-core — the core system | `packages/core/src/` + `packages/core/tests/` |
| root suite | `tests/` |
"""


def _blob(text, sha):
    raw = text.encode("utf-8")
    return {
        "sha": sha,
        "size": len(raw),
        "content": base64.b64encode(raw).decode("ascii"),
    }


def axis_api(repo="acme/widgets", roadmap=GITHUB_ROADMAP_SOURCE):
    """The api fixture map for one repo carrying a roadmap
    and a map (routes + code-map) on its default branch."""
    api = github_api(roadmap, repo)
    api[f"repos/{repo}/contents/design/routes.yaml"] = _blob(
        AXIS_ROUTES, "routes-sha"
    )
    api[f"repos/{repo}/contents/design/code-map.md"] = _blob(
        AXIS_CODEMAP, "codemap-sha"
    )
    return api


def axis_issue(number, body="", **kwargs):
    rec = issue(number, **kwargs)
    rec["body"] = body
    return rec


def axis_pr(number, files=(), **kwargs):
    rec = pr(number, **kwargs)
    rec["files"] = [{"path": p} for p in files]
    return rec


AXIS_ISSUES = [
    axis_issue(1, created="2026-01-01T00:00:00Z"),
    axis_issue(2, created="2026-01-12T00:00:00Z",
               body="Row (predicted): acme-core\n"),
    axis_issue(3, state="CLOSED", created="2026-01-02T00:00:00Z",
               closed="2026-01-13T00:00:00Z",
               body="Row: none — door:status\n"),
    axis_issue(5, created="2025-12-20T00:00:00Z",
               body="Row: none — programme\n"),
    axis_issue(6, created="2025-12-20T00:00:00Z",
               body="Row: none — door:page\n"),
]


AXIS_PRS = [
    axis_pr(10, state="MERGED", merged="2026-01-14T00:00:00Z",
            files=["packages/core/src/mod.py"]),
    axis_pr(11, created="2026-01-03T00:00:00Z", files=["docs/status.md"]),
    axis_pr(13, created="2026-01-15T00:00:00Z", files=["README.md"]),
]


# The door map the db read's document view supplies. A copy of
# the statusdoors fixture, kept here so this file does not
# import another test module.
_DB_ROUTES = """\
version: 1
doors:
  status:
    file: docs/status.md
    read_when: status work
    jobs:
      packet: docs/status.md
"""


_DB_CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| status — the status packet | `packages/gameright-core/src/gameright/core/statuspacket/__init__.py` |
"""


_DB_ROADMAP = """\
milestones:
  M1: Core

items:
  - id: only-piece
    title: Only piece
    milestone: M1
    issue: 31
    status: planned
"""


_DB_READ_AT = "2026-01-16T12:00:01Z"


def _db_issue(number, state="open", opened="2026-01-01T00:00:00Z",
              closed=None, body=""):
    return {
        "number": number,
        "title": f"Issue {number}",
        "state": state,
        "opened_at": opened,
        "closed_at": closed,
        "body": body,
    }


def _db_pr(number, state="open", opened="2026-01-01T00:00:00Z",
           merged=None, files=()):
    return {
        "number": number,
        "title": f"PR {number}",
        "state": state,
        "opened_at": opened,
        "merged_at": merged,
        "files": list(files),
    }


def _db_success_records():
    """One repo's prepared-view answer: the widget window, plus
    a closed citation the roadmap derives, and the design
    documents the door axis and the roadmap read."""
    return {
        "database": "gameright_signal",
        "read_at": _DB_READ_AT,
        "issues": [
            _db_issue(1),
            _db_issue(
                2, opened="2026-01-12T00:00:00Z",
                body="Row: none — door:status\n",
            ),
            _db_issue(
                3, state="closed", opened="2026-01-02T00:00:00Z",
                closed="2026-01-13T00:00:00Z",
            ),
            _db_issue(
                4, state="closed", opened="2025-12-01T00:00:00Z",
                closed="2026-01-05T00:00:00Z",
            ),
            _db_issue(5, opened="2025-12-20T00:00:00Z"),
            _db_issue(
                31, state="closed", opened="2025-11-01T00:00:00Z",
                closed="2025-12-01T00:00:00Z",
            ),
        ],
        "prs": [
            _db_pr(
                10, state="merged", merged="2026-01-14T00:00:00Z",
                files=["docs/status.md"],
            ),
            _db_pr(11, opened="2026-01-03T00:00:00Z"),
            _db_pr(
                12, state="closed", opened="2025-12-01T00:00:00Z",
            ),
            _db_pr(13, opened="2026-01-15T00:00:00Z"),
        ],
        "documents": [
            {"path": "design/roadmap.yaml", "body": _DB_ROADMAP, "sha": "abc"},
            {"path": "design/routes.yaml", "body": _DB_ROUTES, "sha": "def"},
            {"path": "design/code-map.md", "body": _DB_CODEMAP, "sha": "ghi"},
        ],
    }
