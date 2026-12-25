from __future__ import annotations
from pathlib import Path
from ..found import Found, _gh_json, _root, github_stand_down
from ..statusreport import _resolve
from .patterns import _COMMENT_ID_RE, _CROSS_REF_RE, _FILE_CITE_RE, _FILE_SPAN_RE, _URL_RE


def _fetch_issue(repo: str, number: int) -> tuple[dict | None, str | None]:
    """(issue, problem) for one issue through gh: its
    state and creation instant. A source that cannot
    be read is a problem, never a guessed state."""
    data = _gh_json("api", f"repos/{repo}/issues/{number}")
    if not isinstance(data, dict) or not isinstance(data.get("state"), str):
        return None, "the issue could not be read through gh"
    return data, None


def _fetch_comments(repo: str, number: int) -> tuple[list | None, str | None]:
    """(comments, problem) for one issue through gh,
    every page up to ten — rulings are looked for by
    date and by quoted text, and a truncated read
    would hide both. Past the tenth page the read is
    a problem, named, not a silent partial."""
    comments: list = []
    for page in range(1, 11):
        data = _gh_json(
            "api",
            f"repos/{repo}/issues/{number}/comments"
            f"?per_page=100&page={page}",
        )
        if not isinstance(data, list):
            return None, "the issue's comments could not be read through gh"
        comments.extend(data)
        if len(data) < 100:
            return comments, None
    return None, "the issue's comments run past ten pages; the read is capped"


def _citation_candidates(entry: dict, register: dict) -> list[dict]:
    """One Decided entry's pointer candidates, in
    text order: GitHub URLs, ``file:`` citations,
    comment ids (resolvable only with a repo the
    entry itself names), and register-internal
    cross-references to a Decided section's date."""
    text = entry["text"]
    found: list[tuple[int, dict]] = []
    for match in _URL_RE.finditer(text):
        repo = f"{match.group(1)}/{match.group(2)}"
        if match.group(5):
            found.append(
                (
                    match.start(),
                    {
                        "kind": "comment",
                        "repo": repo,
                        "comment": match.group(5),
                        "raw": match.group(0),
                    },
                )
            )
        else:
            found.append(
                (
                    match.start(),
                    {
                        "kind": "pull" if match.group(3) == "pull" else "issue",
                        "repo": repo,
                        "number": match.group(4),
                        "raw": match.group(0),
                    },
                )
            )
    for match in _FILE_CITE_RE.finditer(text):
        token = match.group(1).rstrip(".,;:")
        span = None
        path = token
        span_match = _FILE_SPAN_RE.match(token)
        if span_match:
            path = span_match.group(1)
            span = (
                int(span_match.group(2)),
                int(span_match.group(3) or span_match.group(2)),
            )
        found.append(
            (
                match.start(),
                {
                    "kind": "file",
                    "path": path,
                    "span": span,
                    "raw": match.group(0),
                },
            )
        )
    repo_hint = next(
        (s["repo"] for s in entry["subjects"] if s["repo"]), None
    )
    for match in _COMMENT_ID_RE.finditer(text):
        if repo_hint:
            found.append(
                (
                    match.start(),
                    {
                        "kind": "comment",
                        "repo": repo_hint,
                        "comment": match.group(1),
                        "raw": match.group(0),
                    },
                )
            )
    for match in _CROSS_REF_RE.finditer(text):
        if match.group(1) in register["decided_dates"]:
            found.append(
                (
                    match.start(),
                    {
                        "kind": "cross-ref",
                        "date": match.group(1),
                        "raw": match.group(0),
                    },
                )
            )
    return [candidate for _pos, candidate in sorted(found, key=lambda p: p[0])]


def _fetch_candidate(
    candidate: dict, root: Path
) -> tuple[str | None, str | None]:
    """(body, problem) for one citation candidate: a
    GitHub body as gh returns it, a file's text (the
    named span when the citation names one), or — for
    a register cross-reference — the register itself,
    which stands as its own source."""
    kind = candidate["kind"]
    if kind == "cross-ref":
        return "", None
    if kind == "file":
        path = _resolve(root, candidate["path"])
        if not path.is_file():
            return None, f"the file {candidate['path']} is not in the tree"
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return None, f"the file {candidate['path']} cannot be read as UTF-8 text"
        if candidate["span"]:
            first, last = candidate["span"]
            sliced = text.splitlines()[first - 1 : last]
            if not sliced:
                return None, (
                    f"the span #L{first}-L{last} of "
                    f"{candidate['path']} names no lines"
                )
            text = "\n".join(sliced)
        return text, None
    if kind == "comment":
        data = _gh_json(
            "api",
            f"repos/{candidate['repo']}/issues/comments/{candidate['comment']}",
        )
    elif kind == "pull":
        data = _gh_json(
            "api", f"repos/{candidate['repo']}/pulls/{candidate['number']}"
        )
    else:
        data = _gh_json(
            "api",
            f"repos/{candidate['repo']}/issues/{candidate['number']}",
        )
    if not isinstance(data, dict) or not isinstance(data.get("body"), str):
        return None, "the cited GitHub source could not be read through gh"
    return data["body"], None
