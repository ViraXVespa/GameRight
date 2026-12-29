from __future__ import annotations

from pathlib import Path

from .. import roadmap_doors
from .. import roadmap_rows
from .constants import CODEMAP_REL
from .evidence import (
    _door_evidence,
    _load_codemap,
    _load_doors,
    _read_closing_prs,
    _row_evidence,
)
from .. import roadmap_milestones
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
from .board_read import _issue_record


def _citation_what(it: Item) -> str:
    """How an item names what it cites — its ``issue:`` field's
    number, or its prose citations. The phrase the drift read
    and sync both use for an item whose issues could not be
    read."""
    if it.issue:
        return f"issue #{it.issue}"
    return "cites " + ", ".join(f"#{n}" for n in it.cited_issues)


def _whole_citations(rm: Roadmap, known: dict, unreadable: list):
    """Yield (item, cited, states) for each item whose WHOLE
    citation was read — every cited number has a known state.
    Items citing nothing, items themselves unreadable, and
    items with a partially-read citation are skipped: the drift
    read and the sync pull judge by the same whole-citation
    rule, so the rule lives here once."""
    unreadable_ids = {it.id for it in unreadable}
    for it in rm.items:
        cited = it.cited_issues
        if not cited or it.id in unreadable_ids:
            continue
        states = [known[n]["state"] for n in cited if n in known]
        if len(states) != len(cited):
            continue
        yield it, cited, states


def _taxonomy_sweep(repo: str, known: dict[int, dict]) -> str | None:
    """One unfiltered issue read, merged into `known`: the
    issues the group-label universe cannot see — the ones
    carrying only taxonomy labels (#465), or no label at all.
    The drift read's unclaimed-by-family report stands on this
    read; without it, an issue born with neither a citation nor
    a group label is invisible to every report. Returns None
    when the read ran, else the reason it did not (the caller
    names the gap on the report rather than passing silently
    over partial coverage). One read, capped at 1000 issues
    like the labelled reads."""
    try:
        raw = _gh_json(
            "issue", "list", "--repo", repo, "--state", "all",
            "--limit", "1000", "--json", "number,state,labels,title,milestone",
        )
    except Exception:
        raw = None
    if not isinstance(raw, list):
        return "the unfiltered issue read failed"
    for entry in raw:
        rec = _issue_record(entry)
        if rec is not None and rec[0] not in known:
            known[rec[0]] = rec[1]
    return None


def _read_milestones(repo: str):
    """The repo's GitHub milestones (number, title, state) through
    `gh api` — the native field's board side (#836) — or None when
    the read cannot run, the callers degrading the way the taxonomy
    sweep degrades: the axis is named uncovered, never silently
    passed over. One read, capped at 100 like the API's own page."""
    try:
        raw = _gh_json(
            "api", f"repos/{repo}/milestones?state=all&per_page=100"
        )
    except Exception:
        raw = None
    if not isinstance(raw, list):
        return None
    out = []
    for entry in raw:
        if (
            isinstance(entry, dict)
            and isinstance(entry.get("number"), int)
            and isinstance(entry.get("title"), str)
        ):
            out.append(roadmap_milestones.BoardMilestone(
                number=entry["number"],
                title=entry["title"],
                state=str(entry.get("state") or ""),
            ))
    return out


def _milestone_claims(rm: Roadmap) -> dict[int, tuple[str, str]]:
    """Issue number → (item id, group id) for every issue an
    item's `issue:` field cites: the roadmap's tie the native
    milestone field is assigned from (#836). The group id is ""
    for a holding-pen item — a citation with no group tie."""
    claims: dict[int, tuple[str, str]] = {}
    for it in rm.items:
        gid = rm.group_id_of(it)
        for num in it.issues:
            claims[num] = (it.id, gid)
    return claims


def _row_door_drift(
    root: Path, repo: str, rm: Roadmap, known: dict,
) -> tuple[list[tuple[str, int]], str | None]:
    """The row/door drift lines, each paired with the cited
    issue number it was judged from — the read attributes a
    line to a group through the item citing that issue."""
    drift: list[tuple[str, int]] = []
    # The row axis's derivation misses (#465 as re-keyed): a
    # prediction a measurement contradicts, the `row:` cache
    # label disagreeing with — or standing without — its
    # record, a recorded row the code-map does not declare.
    # Judged per cited issue, once, however many items cite it.
    row_note = None
    map_rows = _load_codemap(root)
    if map_rows:
        valid = roadmap_rows.row_slugs(map_rows)
        prs = _read_closing_prs(repo)
        cited_nums = sorted(
            {n for it in rm.items for n in it.cited_issues if n in known}
        )
        evidence = _row_evidence(repo, cited_nums, known, map_rows, prs)
        for num in cited_nums:
            drift += [
                (line, num)
                for line in roadmap_rows.miss_lines(evidence[num], valid)
            ]
        # The door axis's derivation misses (#469), judged
        # from the same evidence: a record naming a door the
        # routes file does not declare.
        door_list, _dl, _de, _dp, door_reason = _load_doors(root)
        if not door_reason:
            door_evidence = _door_evidence(
                repo, cited_nums, evidence, prs, door_list
            )
            valid_doors = {door.name for door in door_list}
            for num in cited_nums:
                drift += [
                    (line, num)
                    for line in roadmap_doors.door_miss_lines(
                        door_evidence[num], valid_doors
                    )
                ]
        if prs is None:
            row_note = (
                "note: the merged-PR read could not be read on "
                f"{repo} — prediction/measurement misses are not "
                "covered by this report"
            )
    elif map_rows is None:
        row_note = (
            f"note: no {CODEMAP_REL} in this tree — row "
            "derivation misses are not covered by this report"
        )
    return drift, row_note


def _milestone_drift(
    repo: str, rm: Roadmap, known: dict, noun: str,
    ) -> tuple[list[str], str | None]:
    drift: list[str] = []
    # The native-milestone axis (#836): the board's Milestone
    # field against the roadmap's groups and ties — a group
    # with no counterpart, a milestone no group names, an open
    # issue whose assignment differs from its tie. Judged from
    # the same universe (the sweep has merged the whole board
    # into `known` by here); an unreadable milestone list
    # degrades the axis to a note, the sweep's own discipline.
    milestone_note = None
    board_milestones = _read_milestones(repo)
    if board_milestones is None:
        milestone_note = (
            f"note: the GitHub milestone read could not be read "
            f"on {repo} — the milestone field's agreement is not "
            "covered by this report"
        )
    else:
        drift += roadmap_milestones.check_lines(
            roadmap_milestones.plan(
                [(g.id, g.title) for g in rm.groups()],
                noun,
                board_milestones,
                _milestone_claims(rm),
                known,
            ),
            noun,
        )
    return drift, milestone_note
