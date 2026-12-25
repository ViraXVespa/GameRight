"""Roadmap derived-row tests (#465 as re-keyed by the adoption
ruling, 2026-12-13): the area axis derives from the tree's
code-map and the cited issues' evidence — measured from a
closing PR's files, predicted from the row recorded on the
issue in the settled grammar (HQ, 2026-12-13) — and the
`issues` reconciliation reports the derivation misses.

The grammar fixtures are in the exact settled shape: the
record's first line `Row (predicted): <slug>`, a `Satellites:`
line where cross-row, the exception lines `Row: none —
door:<name>` / `Row: none — programme` / a miss reason, the
record standing in the issue BODY (born form) or in a single
migration derivation COMMENT, and the `row:` label riding as
a cache that must agree with the record.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from roadmapkit import FakeGh, TreeCase, gh_issue
from labelskit import M1, SweepGh






CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| Alpha — the alpha system | `src/alpha/` + `src/aone.py` |
| Beta | `src/beta/` |
| Gamma & delta | `src/gamma.py` |
"""


ROWS_SOURCE = """\
milestones:
  M1: Core

items:
  - id: measured-piece
    title: Measured piece
    milestone: M1
    issue: 41
    status: planned
  - id: predicted-piece
    title: Predicted piece
    milestone: M1
    issue: 42
    status: planned
  - id: comment-piece
    title: Comment piece
    milestone: M1
    issue: 43
    status: planned
  - id: none-piece
    title: None piece
    milestone: M1
    issue: 44
    status: planned
  - id: cache-piece
    title: Cache piece
    milestone: M1
    issue: 45
    status: planned
"""


def view(body="", comments=(), state="OPEN", labels=(), title=""):
    return {
        "number": 0, "state": state,
        "labels": [{"name": n} for n in labels], "title": title,
        "body": body,
        "comments": [{"body": c} for c in comments],
    }


def rows_gh(prs=None, extra_views=None, extra_board=()):
    """The board for ROWS_SOURCE: every cited issue on the
    milestone read; bodies/comments on the views; closing PRs
    on the merged-PR read."""
    board = [
        gh_issue(41, "CLOSED", [M1], "Measured"),
        gh_issue(42, "OPEN", [M1], "Predicted"),
        gh_issue(43, "OPEN", [M1], "Comment"),
        gh_issue(44, "OPEN", [M1], "None"),
        gh_issue(45, "OPEN", [M1, "row:beta"], "Cache"),
        *extra_board,
    ]
    views = {
        41: view(state="CLOSED"),
        42: view(
            body="Template prose first.\n"
                 "Row (predicted): beta\nSatellites: alpha\n",
        ),
        43: view(
            body="No record in the body.",
            comments=("Migration derivation.\nRow (predicted): gamma-delta",),
        ),
        44: view(body="Row: none — door:story-scenes"),
        45: view(body="Row (predicted): beta"),
    }
    views.update(extra_views or {})
    if prs is None:
        prs = [{
            "number": 501,
            "files": [
                {"path": "src/alpha/a.py"}, {"path": "src/alpha/b.py"},
                {"path": "src/beta/c.py"}, {"path": "docs/x.md"},
            ],
            "closingIssuesReferences": [{"number": 41}],
        }]
    return RowsGh(labelled={M1: board}, views=views, prs=prs, sweep=[])


class RowsGh(SweepGh):
    """SweepGh that also answers the merged-PR read the row
    axis measures from."""

    def __init__(self, *args, prs=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.prs = prs

    def __call__(self, *args):
        if args[:2] == ("pr", "list"):
            self.calls.append(args)
            if self.fail_lists:
                return None
            import json as _json
            return _json.dumps(self.prs or [])
        return super().__call__(*args)


DRIFT_SOURCE = """\
milestones:
  M1: Core

items:
  - id: contradicted-piece
    title: Contradicted piece
    milestone: M1
    issue: 46
    status: done
  - id: disagreeing-piece
    title: Disagreeing piece
    milestone: M1
    issue: 47
    status: planned
  - id: orphan-label-piece
    title: Orphan label piece
    milestone: M1
    issue: 48
    status: planned
  - id: undeclared-piece
    title: Undeclared piece
    milestone: M1
    issue: 49
    status: planned
  - id: tidy-row-piece
    title: Tidy row piece
    milestone: M1
    issue: 50
    status: planned
"""
