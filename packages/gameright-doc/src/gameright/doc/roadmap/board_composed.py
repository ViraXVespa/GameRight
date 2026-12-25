from __future__ import annotations

from . import board_read
from pathlib import Path
from .. import roadmap_rows
from gameright.core.found import (
    Found,
    _action_result,
    _content_line,
    _fail,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _missing_root,
    _pass,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from .model import Item, Roadmap
from .board_read import REPO_RE, _repo_from_origin
from .constants import _Refused
from .evidence import _cite_label
from .board_query import _connection_overflow, _graphql_board_query, _graphql_record


def _read_board_composed(
    root: Path, rm: Roadmap, opts: dict,
) -> tuple[tuple | None, str]:
    """The composed board read: (the `_read_board` tuple,
    "") when the scoped form serves — the success tuple, or
    the degradation tuple when a cited issue the board does
    not have makes the read partial in the standing sense —
    and (None, why) when the scoped form cannot stand: the
    request did not answer, or a span outgrew its page. A
    repo that cannot be inferred and a missing `gh` answer
    (None, ""): the standing read produces that degradation
    in its own words, and no second wording stands here.
    A malformed --repo refuses, as the standing read's does."""
    repo = str(opts.get("repo") or "")
    if repo:
        if not REPO_RE.fullmatch(repo):
            raise _Refused(
                f"--repo is {repo!r}; a repo is owner/name "
                "(e.g. --repo ViraXVespa/GameRight)."
            )
    else:
        inferred = _repo_from_origin(root)
        if inferred is None:
            return None, ""
        repo = inferred
    if not board_read._gh_on_path():
        return None, ""
    cited = sorted({n for it in rm.items for n in it.cited_issues})
    query = _graphql_board_query(rm, cited, repo)
    resp = _gh_json("api", "graphql", "-f", f"query={query}")
    if not isinstance(resp, dict):
        return None, "the scoped request did not answer"
    data = resp.get("data")
    repository = data.get("repository") if isinstance(data, dict) else None
    if not isinstance(repository, dict):
        return None, "the scoped request did not answer"
    # An error standing on a cited issue's own alias is that
    # issue answering null — the board does not have it, the
    # standing read's unreadable case. Any other error
    # declines the scoped form whole.
    null_aliases: set[str] = set()
    for err in resp.get("errors") or []:
        if not isinstance(err, dict):
            return None, "the scoped request did not answer"
        path = err.get("path")
        if (
            isinstance(path, list) and len(path) == 2
            and path[0] == "repository"
            and isinstance(path[1], str)
            and path[1].startswith("i")
            and path[1][1:].isdigit()
        ):
            null_aliases.add(path[1])
        else:
            return None, "the scoped request did not answer"
    groups = rm.groups()
    for idx in range(len(groups)):
        if _connection_overflow(repository.get(f"g{idx}")):
            return None, "the board outgrew the scoped form"
    records: dict[int, dict] = {}
    for idx in range(len(groups)):
        conn = repository[f"g{idx}"]
        for node in conn.get("nodes") or []:
            rec = _graphql_record(node)
            if rec is not None:
                records[rec[0]] = rec[1]
            if _connection_overflow(
                node.get("labels") if isinstance(node, dict) else None
            ):
                return None, "the board outgrew the scoped form"
    predictions: dict[int, roadmap_rows.Prediction | None] = {}
    closing: dict[int, tuple[int, list[str]]] = {}
    unreadable: list[Item] = []
    for num in cited:
        node = repository.get(f"i{num}")
        if node is None or f"i{num}" in null_aliases:
            for it in rm.items:
                if num in it.cited_issues and it not in unreadable:
                    unreadable.append(it)
            continue
        if not isinstance(node, dict):
            return None, "the scoped request did not answer"
        if (
            _connection_overflow(node.get("labels"))
            or _connection_overflow(node.get("comments"))
            or _connection_overflow(
                node.get("closedByPullRequestsReferences")
            )
        ):
            return None, "the board outgrew the scoped form"
        rec = _graphql_record(node)
        if rec is not None and rec[0] not in records:
            records[rec[0]] = rec[1]
        comments = [
            str(c.get("body") or "")
            for c in (node.get("comments") or {}).get("nodes") or []
            if isinstance(c, dict)
        ]
        predictions[num] = roadmap_rows.find_prediction(
            str(node.get("body") or ""), comments
        )
        closers = [
            pr
            for pr in (
                node.get("closedByPullRequestsReferences") or {}
            ).get("nodes") or []
            if isinstance(pr, dict) and pr.get("state") == "MERGED"
        ]
        if closers:
            winner = min(
                closers,
                key=lambda pr: (
                    str(pr.get("createdAt") or ""),
                    pr.get("number") or 0,
                ),
            )
            files_conn = winner.get("files")
            if _connection_overflow(files_conn):
                return None, "the board outgrew the scoped form"
            closing[num] = (
                winner.get("number") or 0,
                [
                    str(f.get("path"))
                    for f in files_conn.get("nodes") or []
                    if isinstance(f, dict) and f.get("path")
                ],
            )
    if unreadable:
        names = ", ".join(
            f"item {it.id} ({_cite_label(it)})" for it in unreadable
        )
        return (None, "", (
            f"the issue(s) cited by {names} could not be read on "
            f"{repo} through `gh` — the issue(s) may not exist"
        ), None), ""
    bundle = {
        "predictions": predictions,
        "closing_prs": closing,
        "read_report": {
            "form": "scoped",
            "groups": len(groups),
            "records": len(records),
            "cited": len(cited),
            "closing": len(closing),
        },
    }
    return (records, repo, "", bundle), ""


def _board_read_line(report: dict) -> str:
    """The derivation's board line: the read that served,
    stated with its span — the scoped form in one request
    with its counts, the standing form named with the reason
    the scoped form did not serve."""
    if report.get("form") == "scoped":
        return (
            "board read in one scoped request: "
            f"{report['groups']} group span(s), "
            f"{report['records']} issue record(s), "
            f"{report['cited']} cited issue(s) with their "
            f"evidence, {report['closing']} of them closed "
            "by a merged PR (issue #1717)"
        )
    return (
        "board read in the standing many-request form: "
        f"{report.get('declined', 'the scoped form did not serve')} "
        "(issue #1717)"
    )
