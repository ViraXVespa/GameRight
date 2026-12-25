from __future__ import annotations
from pathlib import Path
from ..doclayout import tree_path
from .citations import _PROSE_FIELDS, _field_issues, _prose_citations, _roadmap_items


ROADMAP_REL = "design/roadmap.yaml"


def read_issue_coverage(root: Path, issue: int) -> dict:
    """The issue-coverage read for one tree and one
    build issue: {state, items, item, via, status,
    problem}. state is ``covered`` (an item cites the
    issue and its stored status does not deny the
    build), ``uncovered`` (no item cites it),
    ``disagreeing`` (the citing item's stored status
    is planned — not started — over a build that
    exists and is landing), ``absent`` (no roadmap
    stands in the tree) or ``unread`` (the roadmap
    stands but its items could not be taken, with the
    problem named). The field citation is the tie,
    as in the derivation: where a field citation and
    a prose citation both name the issue, the
    field-citing item is the covering item."""
    empty = {
        "items": 0,
        "item": "",
        "via": "",
        "status": "",
        "problem": "",
    }
    path = tree_path(root, ROADMAP_REL)
    if not path.is_file():
        return {**empty, "state": "absent"}
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return {
            **empty,
            "state": "unread",
            "problem": "the file cannot be read as UTF-8 text",
        }
    items, problem = _roadmap_items(text)
    if problem:
        return {**empty, "state": "unread", "problem": problem}
    field_hit: dict | None = None
    prose_hit: dict | None = None
    for item in items:
        if issue in _field_issues(item.get("issue", "")):
            field_hit = item
            break
        if prose_hit is None and any(
            issue in _prose_citations(item.get(key, ""))
            for key in _PROSE_FIELDS
        ):
            prose_hit = item
    hit = field_hit if field_hit is not None else prose_hit
    if hit is None:
        return {**empty, "state": "uncovered", "items": len(items)}
    status = hit.get("status", "") or "planned"
    return {
        "state": "disagreeing" if status == "planned" else "covered",
        "items": len(items),
        "item": hit.get("id", ""),
        "via": "field" if field_hit is not None else "prose",
        "status": status,
        "problem": "",
    }


def _issue_coverage_lines(issue: int, cov: dict) -> list[str]:
    """The verdict's issue-coverage lines: the build's
    roadmap coverage named — covered, uncovered with
    its remedy, disagreeing with its remedy, or the
    read's own failure named — never silence over a
    question the run was asked."""
    state = cov["state"]
    if state == "absent":
        return [
            f"issue coverage: no roadmap stands at "
            f"{ROADMAP_REL}, so whether issue #{issue} "
            "is covered by the roadmap could not be "
            "read — the build's roadmap coverage is "
            "unexamined on this run, and the verdict "
            "above covers the declared set alone"
        ]
    if state == "unread":
        return [
            f"issue coverage: {ROADMAP_REL} could not "
            f"be read ({cov['problem']}), so issue "
            f"#{issue}'s roadmap coverage is unknown — "
            "nothing is guessed from it"
        ]
    if state == "uncovered":
        return [
            f"issue coverage: uncovered — issue "
            f"#{issue} is cited by no item in "
            f"{ROADMAP_REL} ({cov['items']} item(s) "
            "read), so this build lands untracked: "
            "the roadmap check compares stored state "
            "against derived state and cannot see an "
            "absence from both. Remedy: add the item "
            "through the roadmap's own machinery "
            "(gameright doc roadmap add) in this same "
            "landing, or record the exemption on the "
            "PR. The line is a warning; the verdict "
            "above stands on the declared set"
        ]
    item = cov["item"] or "(no id)"
    if state == "disagreeing":
        return [
            f"issue coverage: roadmap item {item} "
            f"cites issue #{issue} with stored status "
            "planned — not started — but a build "
            "naming the issue is landing, so the "
            "record denies the work it tracks. "
            "Remedy: set the item's stored status "
            "through the roadmap's own machinery "
            "(gameright doc roadmap set) in this same "
            "landing. The line is a warning; the "
            "verdict above stands on the declared set"
        ]
    via = (
        "its issue: field"
        if cov["via"] == "field"
        else "an also-cites clause in its prose"
    )
    return [
        f"issue coverage: covered — roadmap item "
        f"{item} cites issue #{issue} in {via} with "
        f"stored status {cov['status']}, and a "
        "landing build contradicts no part of that "
        "record"
    ]
