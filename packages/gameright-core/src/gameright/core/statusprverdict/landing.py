from __future__ import annotations
from ..found import Found


def landing_verdict(pr: dict, issue_payload: object | None,
                    scan_lines=None, scan_fields=None) -> Found:
    lines = [
        f"PR verify: the PR read stands closed with a merge "
        f"instant ({pr['merged_at']}) — the PR stands merged"
        + (
            f" at {pr['merge_commit_sha']}."
            if pr["merge_commit_sha"]
            else "."
        )
    ]
    fields: dict = {"state": "landed", "merged_at": pr["merged_at"],
                    **(scan_fields or {})}
    status = "PASS"
    if issue_payload is not None:
        if not isinstance(issue_payload, dict) or not isinstance(
            issue_payload.get("state"), str
        ):
            lines.append(
                "PR verify: the issue read handed is not an issue "
                "read (no state at its head) — the landing's issue "
                "half stands unread."
            )
            fields["state"] = "refused"
            fields["error"] = "bad-issue-read"
            return Found(lines=lines, status="FAIL", fields=fields)
        issue_state = issue_payload["state"].lower()
        fields["issue_state"] = issue_state
        if issue_state == "closed":
            lines.append(
                "PR verify: the closing issue stands closed on "
                "its read — the landing's record agrees with the "
                "merge."
            )
        else:
            lines.append(
                "PR verify: the closing issue stands OPEN on its "
                "read — auto-close can miss; close it by hand, "
                "with the landing note, before this landing is "
                "called verified."
            )
            fields["state"] = "landed-issue-open"
            status = "FAIL"
    else:
        lines.append(
            "PR verify: no issue read was handed — the landing's "
            "issue half stands unread; hand it (--issue-read) to "
            "verify the closure from the record."
        )
    # The body-scan section (issue #787), as on
    # the merge verdict.
    lines.extend(scan_lines or [])
    lines.append(
        "PR verify: the remote branch's deletion is no connector "
        "read's field — it is verified through gh, the fallback "
        "for what the connector's surface does not cover."
    )
    return Found(lines=lines, status=status, fields=fields)
