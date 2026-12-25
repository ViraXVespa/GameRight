from __future__ import annotations
import base64
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso
from .record import CODEMAP_REL, issue_entry, parse_vocabulary


def _read_board(repo: str) -> tuple[list[dict] | None, str]:
    """(issue records, problem) for one repo's open
    issues: number, body, comments and label names in
    one read. A failed read is a problem and no list —
    the check names the unknown rather than reading
    silence as a clean board."""
    if not _gh_on_path():
        return None, (
            "the GitHub CLI (`gh`) is not on PATH; the check "
            "reads boards through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        )
    records = _gh_json(
        "issue", "list", "--repo", repo, "--state", "open",
        "--limit", "1000", "--json",
        "number,body,comments,labels",
    )
    if not isinstance(records, list):
        return None, (
            f"could not read open issues from {repo} "
            "through `gh` (no network, or `gh` is not signed in)"
        )
    return _entries(records), ""


def _read_vocabulary(repo: str) -> tuple[set[str] | None, str]:
    """(row slugs, state) for one board's
    design/code-map.md, read through the GitHub
    contents API (the gauges check's transport for a
    committed file). State is ``read`` when a
    vocabulary was derived, ``absent`` when the board
    positively carries no code-map (its design listing
    answered without one), and ``failed`` when the
    read did not answer — absence is claimed only from
    an answer, never from a silence."""
    if not _gh_on_path():
        return None, "failed"
    blob = _gh_json("api", f"repos/{repo}/contents/{CODEMAP_REL}")
    content = blob.get("content") if isinstance(blob, dict) else None
    if isinstance(content, str) and content:
        try:
            text = base64.b64decode(content).decode("utf-8-sig")
        except (ValueError, UnicodeDecodeError):
            return None, "failed"
        vocabulary = parse_vocabulary(text)
        if vocabulary is None:
            return None, "failed"
        return vocabulary, "read"
    listing = _gh_json("api", f"repos/{repo}/contents/design")
    if isinstance(listing, list):
        names = {
            entry.get("name")
            for entry in listing
            if isinstance(entry, dict)
        }
        if "code-map.md" not in names:
            return None, "absent"
    return None, "failed"


def _board_entry(repo: str) -> dict:
    """One board's drift record: its issues judged
    against its own vocabulary, or the board marked
    unverified with the problem named."""
    records, problem = _read_board(repo)
    if records is None:
        return {
            "repo": repo,
            "verdict": "unverified",
            "issues": [],
            "vocabulary": "unread",
            "problem": problem,
        }
    vocabulary, vocab_state = _read_vocabulary(repo)
    issues: list[dict] = []
    for rec in records:
        label_names = [
            label.get("name")
            for label in rec.get("labels") or []
            if isinstance(label, dict)
        ]
        issues.append(
            issue_entry(
                rec["number"],
                rec.get("body"),
                rec.get("comments") or [],
                label_names,
                vocabulary,
            )
        )
    issues.sort(key=lambda entry: entry["issue"])
    return {
        "repo": repo,
        "verdict": "read",
        "issues": issues,
        "vocabulary": vocab_state,
        "problem": "",
    }
