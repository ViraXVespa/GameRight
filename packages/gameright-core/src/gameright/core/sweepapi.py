"""The sweep's GitHub API layer (issue #676).

The enumeration and the edit, through the ``gh`` seam
in ``found`` — the same discipline the status packet
reads by. Enumeration is two paginated list reads: the
issues list (a PR is an issue with a ``pull_request``
key, so bodies of both ride it) and the repo-wide
issue-comments list. The edit is one PATCH per item,
its payload riding a temp file so a body of any size
or shape survives the trip unescaped; the read-back is
one GET per edited item, and the handler requires it to
stand byte-identical to the verified plan.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from .found import _gh


def api_list(endpoint: str) -> list | None:
    """One paginated API list read: every page's array,
    concatenated. ``gh api --paginate`` prints one JSON
    array per page back to back, so the stream is decoded
    array by array. None on any failure — the caller
    refuses in plain words."""
    out = _gh("api", "--paginate", endpoint)
    if out is None:
        return None
    items: list = []
    decoder = json.JSONDecoder()
    text = out.strip()
    at = 0
    while at < len(text):
        try:
            page, at = decoder.raw_decode(text, at)
        except ValueError:
            return None
        if not isinstance(page, list):
            return None
        items.extend(page)
        while at < len(text) and text[at].isspace():
            at += 1
    return items


def api_patch(endpoint: str, body: str) -> bool:
    """PATCH one item's body. The payload rides a temp
    file (``--input``) so a body of any size or shape
    survives the trip unescaped."""
    with tempfile.NamedTemporaryFile(
        "w", suffix=".json", encoding="utf-8", delete=False
    ) as handle:
        json.dump({"body": body}, handle)
        payload = handle.name
    try:
        return _gh("api", "--method", "PATCH", endpoint, "--input", payload) is not None
    finally:
        Path(payload).unlink(missing_ok=True)


def api_body(endpoint: str) -> str | None:
    """Read one item's current body back through the API
    — the read-back half of the verification."""
    data = None
    out = _gh("api", endpoint)
    if out is not None:
        try:
            data = json.loads(out)
        except ValueError:
            data = None
    if not isinstance(data, dict):
        return None
    body = data.get("body")
    return body if isinstance(body, str) else "" if body is None else None


class Item:
    """One enumerated surface: an issue/PR body or one
    comment, with the endpoints that read and write it."""

    def __init__(self, kind: str, label: str, body: str, endpoint: str) -> None:
        self.kind = kind  # "issue" | "pull-request" | "comment"
        self.label = label  # "#12" or "#12 comment 345"
        self.body = body
        self.endpoint = endpoint


def enumerate_items(repo: str) -> tuple[list[Item], str]:
    """(items, problem): every issue and PR body and
    every issue comment on the repo, through the API.
    PRs ride the issues list (a PR is an issue with a
    ``pull_request`` key); comments ride the repo-wide
    issue-comments list, each naming its issue through
    its ``issue_url``."""
    issues = api_list(f"repos/{repo}/issues?state=all&per_page=100")
    if issues is None:
        return [], f"the issues of {repo} could not be listed through the GitHub API"
    comments = api_list(f"repos/{repo}/issues/comments?per_page=100")
    if comments is None:
        return [], f"the comments of {repo} could not be listed through the GitHub API"
    items: list[Item] = []
    for entry in issues:
        if not isinstance(entry, dict) or not isinstance(entry.get("number"), int):
            continue
        number = entry["number"]
        kind = "pull-request" if entry.get("pull_request") else "issue"
        body = entry.get("body")
        items.append(Item(
            kind, f"#{number}", body if isinstance(body, str) else "",
            f"repos/{repo}/issues/{number}",
        ))
    for entry in comments:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), int):
            continue
        issue_url = str(entry.get("issue_url") or "")
        number = issue_url.rsplit("/", 1)[-1]
        body = entry.get("body")
        items.append(Item(
            "comment", f"#{number} comment {entry['id']}",
            body if isinstance(body, str) else "",
            f"repos/{repo}/issues/comments/{entry['id']}",
        ))
    return items, ""
