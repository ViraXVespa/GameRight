from __future__ import annotations
from pathlib import Path
from .. import roadmap_doors
from .. import roadmap_labels
from .. import roadmap_milestones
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
from .constants import CODEMAP_REL
from .model import Roadmap
from .issues_axes import _citation_what, _milestone_claims, _read_milestones, _taxonomy_sweep, _whole_citations
from .board_claims import _claimed_by_citation, _claimed_by_issue, _derived_status
from .evidence import _door_evidence, _load_codemap, _load_doors, _read_closing_prs, _row_evidence
from .board_read import _group_label_prefix, _issues_info, _read_universe
from .issues_labels import _label_drift, _state_drift
from .issues_axes import _row_door_drift, _milestone_drift


def _do_issues(root: Path, rm: Roadmap, opts: dict) -> Found:
    got = _read_universe(root, rm, opts, "drift read", "", _issues_info)
    if isinstance(got, Found):
        return got
    repo, known, unreadable = got
    prefix = _group_label_prefix(rm)
    noun = rm.group_noun
    named = [it for it in rm.items if it.issue]
    if not known and not unreadable:
        # The #64 rule: no universe was read, so there is nothing a
        # PASS could honestly claim — say so instead.
        return _issues_info([
            f"nothing to reconcile on {repo}: no issue carries a "
            f"{prefix}<id> label and no roadmap item names an issue."
        ], repo)
    sweep_gap = _taxonomy_sweep(repo, known)
    claimed = _claimed_by_issue(named)
    claimed_any = _claimed_by_citation(rm.items)
    declared = {g.id for g in rm.groups()}
    label_lines, taxonomy_lines, mismatch_lines = _label_drift(
        rm, known, claimed, claimed_any, prefix, noun
    )
    state_lines, layer_lines = _state_drift(rm, known, unreadable)
    row_pairs, row_note = _row_door_drift(root, repo, rm, known)
    # A row/door line attributes through the item citing its
    # issue — the first claimant in source order, over the
    # whole citation (the field and the prose alike).
    cite_group: dict[int, str] = {}
    for it in rm.items:
        gid = rm.group_id_of(it)
        if gid in declared:
            for num in it.cited_issues:
                cite_group.setdefault(num, gid)
    row_lines = [
        (line, cite_group.get(num)) for line, num in row_pairs
    ]
    unreadable_lines = []
    for it in unreadable:
        what = _citation_what(it)
        gid = rm.group_id_of(it)
        unreadable_lines.append((
            f"item {it.id} names {what}, which could not be "
            f"read on {repo} — the issue may not exist",
            gid if gid in declared else None,
        ))
    milestone_lines, milestone_note = _milestone_drift(repo, rm, known, noun)
    sweep_note = None
    if sweep_gap is not None:
        sweep_note = (
            f"note: the taxonomy sweep could not be read on {repo} "
            f"({sweep_gap}) — issues carrying only lane:/desk:/state: "
            "labels may be missing from this report"
        )
    notes = [
        note for note in (sweep_note, row_note, milestone_note)
        if note is not None
    ]
    # The kinds, in the read's standing order. The taxonomy and
    # milestone-field kinds name no declared group and are not
    # split by group; every other kind attributes at generation.
    kinds: list[tuple[str, list[tuple[str, str | None]], bool]] = [
        (f"unclaimed {noun} labels", label_lines, True),
        ("unclaimed taxonomy labels",
         [(line, None) for line in taxonomy_lines], False),
        ("label mismatches on claimed issues", mismatch_lines, True),
        ("state drift", state_lines, True),
        ("label-layer drift", layer_lines, True),
        ("row and door drift", row_lines, True),
        ("unreadable citations", unreadable_lines, True),
        ("milestone-field drift",
         [(line, None) for line in milestone_lines], False),
    ]
    whole = [line for _name, lines, _split in kinds for line, _g in lines]
    if not whole:
        pass_lines = [
            f"roadmap issues ok: {len(known)} issue(s) read from {repo} — "
            f"{noun} labels, citations and states all agree"
        ]
        pass_lines += notes
        return _pass(
            pass_lines,
            repo=repo, issues=len(known), drift=0,
        )
    total = len(whole)
    scope = str(opts.get("milestone") or opts.get("pillar") or "")
    if scope and scope not in declared:
        ids = ", ".join(g.id for g in rm.groups()) or "none declared"
        return _fail([
            f"no {noun} {scope} stands in this roadmap — the "
            f"declared {noun}s are: {ids}"
        ], repo=repo, issues=len(known), drift=total)
    if opts.get("all"):
        lines = [f"{total} roadmap/GitHub drift item(s) against {repo}:"]
        lines += [f"- {d}" for d in whole]
        lines += notes
        return _fail(lines, repo=repo, issues=len(known), drift=total)
    unsplit = sum(
        len(lines) for _name, lines, split in kinds if not split
    )
    if scope:
        scoped = [
            line for _name, lines, split in kinds if split
            for line, gid in lines if gid == scope
        ]
        header = (
            f"{len(scoped)} roadmap/GitHub drift item(s) against "
            f"{repo} in {noun} {scope}:"
        )
        closing = (
            f"the whole read stands at {total} drift item(s); the "
            f"kinds a {noun} scope cannot hold (taxonomy labels, "
            f"the milestone field) stand at {unsplit}; every drift "
            "line: gameright doc roadmap issues --all"
        )
        if not scoped:
            return _pass(
                [f"roadmap issues ok in {noun} {scope}: no drift "
                 f"names this {noun}"] + notes + [closing],
                repo=repo, issues=len(known), drift=0,
            )
        return _fail(
            [header] + [f"- {d}" for d in scoped] + notes + [closing],
            repo=repo, issues=len(known), drift=len(scoped),
        )
    lines = [f"{total} roadmap/GitHub drift item(s) against {repo}:"]
    for name, section, _split in kinds:
        if section:
            lines.append(f"  {name}: {len(section)}")
    group_counts: dict[str, int] = {}
    for _name, section, split in kinds:
        if split:
            for _line, gid in section:
                if gid is not None:
                    group_counts[gid] = group_counts.get(gid, 0) + 1
    for g in rm.groups():
        if group_counts.get(g.id):
            lines.append(f"  {noun} {g.id}: {group_counts[g.id]}")
    if unsplit:
        lines.append(
            "  (the taxonomy and milestone-field kinds are not "
            f"split by {noun})"
        )
    lines += notes
    scope_arg = "milestone" if rm.mode == "milestones" else "pillar"
    lines.append(
        f"one {noun}'s drift: gameright doc roadmap issues "
        f"--{scope_arg} <id>; every drift line: gameright doc "
        "roadmap issues --all"
    )
    return _fail(lines, repo=repo, issues=len(known), drift=total)
