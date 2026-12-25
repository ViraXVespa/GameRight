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
    drift = _label_drift(rm, known, claimed, claimed_any, prefix, noun)
    drift += _state_drift(rm, known, unreadable)
    row_drift, row_note = _row_door_drift(root, repo, rm, known)
    drift += row_drift
    for it in unreadable:
        what = _citation_what(it)
        drift.append(
            f"item {it.id} names {what}, which could not be "
            f"read on {repo} — the issue may not exist"
        )
    milestone_drift, milestone_note = _milestone_drift(repo, rm, known, noun)
    drift += milestone_drift
    sweep_note = None
    if sweep_gap is not None:
        sweep_note = (
            f"note: the taxonomy sweep could not be read on {repo} "
            f"({sweep_gap}) — issues carrying only lane:/desk:/state: "
            "labels may be missing from this report"
        )
    if drift:
        lines = [f"{len(drift)} roadmap/GitHub drift item(s) against {repo}:"]
        lines += [f"- {d}" for d in drift]
        if sweep_note:
            lines.append(sweep_note)
        if row_note:
            lines.append(row_note)
        if milestone_note:
            lines.append(milestone_note)
        return _fail(lines, repo=repo, issues=len(known), drift=len(drift))
    pass_lines = [
        f"roadmap issues ok: {len(known)} issue(s) read from {repo} — "
        f"{noun} labels, citations and states all agree"
    ]
    if sweep_note:
        pass_lines.append(sweep_note)
    if row_note:
        pass_lines.append(row_note)
    if milestone_note:
        pass_lines.append(milestone_note)
    return _pass(
        pass_lines,
        repo=repo, issues=len(known), drift=0,
    )
