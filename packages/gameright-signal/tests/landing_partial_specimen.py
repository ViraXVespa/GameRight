"""The partial-landing specimen (issue #1529): PR #1496
and GR #1309. The night's prose said the issue stood
open on the successor-feed remainder; the closing read
no declaration and closed the issue whole. The
``Partial:`` line below is the declaration the closing
now reads. The prose beside it is not a key.
"""

from __future__ import annotations

REMAINDER = "the successor feed remains staged behind GR #1187"

ENTRY = {
    "id": "gr-1309-partial-landing",
    "captured": (
        "2026-12-20T08:48:07Z, PR #1496 merge 8bcc8357, "
        "GR #1309 left open on the successor feed"
    ),
    "repo": "ViraXVespa/GameRight",
    "pr": {
        "number": 1496,
        "title": "The staffing consumer wakes the owning desk (GR #1309)",
        "state": "closed",
        "merged_at": "2026-12-20T08:48:07Z",
        "merge_commit_sha": "8bcc8357",
        "html_url": "https://github.com/ViraXVespa/GameRight/pull/1496",
        "head": {"ref": "seat/1309-staffing", "sha": "8bcc8357"},
        "body": (
            "The successor feed remains staged behind GR #1187 and "
            "the issue stands open on that remainder.\n\n"
            f"Partial: #1309 — {REMAINDER}\n\n"
            "Refs #1309\n"
        ),
    },
    "checks": {
        "total_count": 1,
        "check_runs": [{
            "name": "tests",
            "status": "completed",
            "conclusion": "success",
            "started_at": "2026-12-20T08:40:00Z",
        }],
    },
    "issue_states": {"1309": "open"},
    "scrap": {
        "clone": "/home/hatch/workspace/GameRight",
        "worktree": "/home/hatch/workspace/worktrees/GameRight/staffing-1309",
        "branch": "seat/1309-staffing",
    },
    "expected": {
        "plan": "run",
        "issue": 1309,
        "issue_action": "partial",
        "remainder": REMAINDER,
        "pickup": "sweep",
        "receipt_head": "- PR #1496 (merge 8bcc8357) — GR #1309:",
        "checks_phrase": "all settled green",
    },
}
