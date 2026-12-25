from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .. import statuspacket
from ..found import Found, _root
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso
from .board import _board_entry


PROVENANCE = (
    "boards read through `gh` at {at}: open issues with "
    "their bodies, comments and labels from `gh issue "
    "list --state open --json number,body,comments,"
    "labels`; each board's row vocabulary from its "
    "design/code-map.md read through the GitHub "
    "contents API in the same run; records parsed in "
    "the derivation grammar roadmap_rows reads — the "
    "body's record first, then the first "
    "record-carrying comment"
)


_KINDS = (
    "disagreement",
    "record-without-label",
    "label-without-record",
    "multi-label",
    "undeclared",
)


def compute_section(boards: list[dict], moment: datetime) -> dict:
    """The check's section over one board record per
    repo. The state is ``unverified`` when any board
    could not be read (the sweep did not cover the
    boards, so no clean verdict stands), ``drifted``
    when any finding stands on a read board, and
    ``clean`` otherwise."""
    repos: list[dict] = []
    counts = {
        "issues": 0, "in_scope": 0, "agreements": 0,
        **{kind: 0 for kind in _KINDS},
    }
    any_unread = False
    for board in boards:
        repo = board["repo"]
        if board.get("verdict") != "read":
            any_unread = True
            entry = {
                "repo": repo,
                "verdict": "unverified",
                "issues": [],
                "vocabulary": board.get("vocabulary", "unread"),
            }
            if board.get("problem"):
                entry["problem"] = board["problem"]
            repos.append(entry)
            continue
        for item in board["issues"]:
            counts["issues"] += 1
            if item["in_scope"]:
                counts["in_scope"] += 1
            if item["in_scope"] and not item["findings"]:
                counts["agreements"] += 1
            for finding in item["findings"]:
                counts[finding["kind"]] += 1
        repos.append(board)
    findings_total = sum(counts[kind] for kind in _KINDS)
    if any_unread:
        state = "unverified"
    elif findings_total:
        state = "drifted"
    else:
        state = "clean"
    return {
        "state": state,
        "repos": repos,
        "counts": counts,
        "provenance": PROVENANCE.format(at=_iso(moment)),
    }


def _display(repo: str) -> str:
    return repo.rsplit("/", 1)[-1]


def section_lines(section: dict) -> list[str]:
    """The drift report in plain words: every finding
    named with its issue, its board and its remedy;
    every read board's agreement and scope counts
    stated; an unread board named as unverified."""
    lines: list[str] = []
    for repo_entry in section["repos"]:
        repo = repo_entry["repo"]
        name = _display(repo)
        if repo_entry["verdict"] == "unverified":
            lines.append(
                f"Rows check: {repo} could not be read "
                f"({repo_entry.get('problem', '')}), so its "
                "row cache is unverified — silence is not "
                "a clean board."
            )
            continue
        issues = repo_entry["issues"]
        in_scope = [i for i in issues if i["in_scope"]]
        agreements = sum(
            1 for i in in_scope if not i["findings"]
        )
        for item in issues:
            for finding in item["findings"]:
                lines.append(
                    f"Rows check: {name} #{item['issue']} "
                    f"{finding['detail']}."
                )
        vocab = repo_entry["vocabulary"]
        if vocab == "read":
            vocab_words = "its code-map vocabulary was read"
        elif vocab == "absent":
            vocab_words = (
                "it carries no design/code-map.md, so no "
                "undeclared judgement stands for it"
            )
        else:
            vocab_words = (
                "its code-map vocabulary could not be "
                "read, so no undeclared judgement stands "
                "for it"
            )
        lines.append(
            f"Rows check: {name} — {len(issues)} open "
            f"issue(s), {len(in_scope)} inside the triage "
            f"system, {agreements} in agreement; {vocab_words}."
        )
    counts = section["counts"]
    total = sum(counts[kind] for kind in _KINDS)
    if section["state"] == "clean":
        lines.append(
            f"Rows check: every watched board's row "
            f"cache agrees with its records "
            f"({counts['in_scope']} issue(s) inside the "
            "triage system, all in agreement)."
        )
    elif section["state"] == "drifted":
        lines.append(
            f"Rows check: {total} drift finding(s) stand "
            "above — the cache and its source disagree, "
            "and a desk filtering by a label reads the "
            "cache, not the record."
        )
    else:
        lines.append(
            f"Rows check: {total} drift finding(s) stand "
            "on the boards that were read, and at least "
            "one board went unread — the sweep is "
            "incomplete, so no clean verdict stands."
        )
    return lines


def run_rows_check(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, section) for one standalone check. The
    inputs are validated exactly as the report
    validates them — a config problem, an empty repo
    pool — and each refuses in plain words before any
    board is read. Nothing is written and no watermark
    moves: the watermark file is not even opened. The
    run fails on any state but clean."""
    moment = now if now is not None else datetime.now(timezone.utc)
    config, problems = statuspacket.load_config(root)
    if problems:
        return Found(
            lines=problems + ["The check did not run."],
            status="FAIL",
            fields={"requester": requester, "error": "bad-config"},
        ), None
    watch = statuspacket.resolve_watch(
        config, requester, repos_override, "", ""
    )
    if not watch.repos:
        return Found(
            lines=[
                f"no repos are configured for requester "
                f"{watch.requester!r}: pass --repo owner/name, "
                f"or name a pool in {statuspacket.CONFIG_REL}. "
                "A check over an empty pool would say nothing, "
                "so the check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-repos"},
        ), None
    boards = [_board_entry(repo) for repo in watch.repos]
    section = compute_section(boards, moment)
    counts = section["counts"]
    total = sum(counts[kind] for kind in _KINDS)
    lines = [
        f"rows check for requester {watch.requester!r} "
        f"({len(watch.repos)} repo(s), {counts['issues']} "
        f"open issue(s) read, {counts['in_scope']} inside "
        f"the triage system, {total} drift finding(s))",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "clean" else "FAIL"
    fields = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "issues": counts["issues"],
        "in_scope": counts["in_scope"],
        "agreements": counts["agreements"],
        "disagreements": counts["disagreement"],
        "record_without_label": counts["record-without-label"],
        "label_without_record": counts["label-without-record"],
        "multi_label": counts["multi-label"],
        "undeclared": counts["undeclared"],
        "state": section["state"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def rows_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status rows-check``."""
    found, _section = run_rows_check(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
