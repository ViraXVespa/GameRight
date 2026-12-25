from __future__ import annotations
from pathlib import Path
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
from .model import Roadmap
from .board_composed import _board_read_line, _read_board_composed
from .evidence import _cite_label
from .board_snapshot import _read_board_snapshot
from .board_read import _read_universe


def _read_board(
    root: Path, rm: Roadmap, opts: dict,
) -> tuple[dict[int, dict] | None, str, str, dict | None]:
    """(records, repo, "", the evidence bundle) — the live
    record (state, labels, title) of every issue the roadmap's
    items cite, the repo they were read from, and — when the
    read stood on a snapshot — the bundle the snapshot held
    (each cited issue's recorded prediction and the
    closing-PR map), for the derivation's area axes to stand
    on without a second read. A live read's bundle is None:
    its area axes make their own reads, and the caller
    captures the whole — records and bundle together — into
    the snapshot when `--board-records-out` names one (the
    write stands in `_derive`, after the area axes have read,
    since issue #1676). Or (None, "", reason, None) when the
    board cannot be read whole. The read is `_read_universe`
    itself (the drift read's universe: group labels plus the
    issues items name), so derivation stands on exactly the
    read `issues` and `sync` already trust. A partial read is
    no read: a cited issue that could not be read degrades the
    whole derivation, with the reason named.

    Two opts pin the read to one board (issue #1257):
    `--board-records <file>` reads the whole board — records,
    evidence, closing PRs — from a snapshot file instead of
    the live board, and `--board-records-out <file>` writes
    the board a live derivation just read to a snapshot file,
    for a later read to stand on."""
    records, repo, reason, bundle, _line = _read_board_full(
        root, rm, opts
    )
    return records, repo, reason, bundle


def _read_board_full(
    root: Path, rm: Roadmap, opts: dict,
) -> tuple[dict[int, dict] | None, str, str, dict | None, str]:
    """`_read_board` with the read's own provenance line:
    (records, repo, reason, bundle, board line) — the line
    states which form of the gather served and its span
    (issue #1717), and stands empty when the read stood on
    a snapshot, a form the caller named itself.

    A live read tries the composed scoped form first
    (`_read_board_composed`): one request for the whole
    gather. When the scoped form cannot stand — the board
    outgrew its scope, or the request did not answer — the
    standing many-request read below serves instead, and
    the line names the fallback and its reason; the board
    the derivation stands on is the same either way."""
    snapshot = str(opts.get("board_records") or "")
    if snapshot:
        records, repo, reason, bundle = _read_board_snapshot(
            rm, snapshot
        )
        return records, repo, reason, bundle, ""
    composed, declined = _read_board_composed(root, rm, opts)
    if composed is not None:
        records, repo, reason, bundle = composed
        line = ""
        if bundle is not None and "read_report" in bundle:
            line = _board_read_line(bundle["read_report"])
        return records, repo, reason, bundle, line
    captured: list[str] = []

    def info(lines: list[str], repo: str = "") -> Found:
        captured.extend(lines)
        return Found(lines=lines, status="INFO", fields={})

    got = _read_universe(root, rm, opts, "derivation", "", info)
    if isinstance(got, Found):
        line = captured[0] if captured else "the GitHub read did not run"
        reason = line.removesuffix(" The derivation was not run.")
        return None, "", reason.rstrip(), None, ""
    repo, known, unreadable = got
    if unreadable:
        names = ", ".join(
            f"item {it.id} ({_cite_label(it)})" for it in unreadable
        )
        return None, "", (
            f"the issue(s) cited by {names} could not be read on "
            f"{repo} through `gh` — the issue(s) may not exist"
        ), None, ""
    line = ""
    if declined:
        line = _board_read_line(
            {"form": "standing", "declined": declined}
        )
    return known, repo, "", None, line


def _read_issue_records(
    root: Path, rm: Roadmap, opts: dict,
) -> tuple[dict[int, dict] | None, str]:
    """(records, "") — `_read_board` without the repo: the
    live record of every issue the roadmap's items cite, or
    (None, reason) when the board cannot be read whole."""
    records, _repo, reason, _bundle = _read_board(root, rm, opts)
    return records, reason


def _read_issue_states(
    root: Path, rm: Roadmap, opts: dict,
) -> tuple[dict[int, str] | None, str]:
    """(states, "") — the live state of every issue the roadmap's
    items cite — or (None, reason) when the board cannot be read
    whole. `_read_issue_records` with the labels stripped: the
    state-only view the state derivation was first built on."""
    records, reason = _read_issue_records(root, rm, opts)
    if records is None:
        return None, reason
    return {num: rec["state"] for num, rec in records.items()}, ""
