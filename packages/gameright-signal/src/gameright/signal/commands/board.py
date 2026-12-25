from __future__ import annotations
import json
import time
from pathlib import Path
from gameright.core.found import Found
from ..boardstate import (
    JOURNAL_FLAG_FORMS, BlockerRef, apply_plan, plan_lines, read_board,
    reconcile_board,
)
from ..census import run_census
from ..sources_live import GhBoardActs, GhGitHubSource
from .common import _emit, _journal_for, _split


def census_cmd(ctx) -> tuple[str, dict]:
    repos = _split(getattr(ctx.args, "repos", ""))
    if not repos:
        return _emit(ctx, Found(lines=["name the repos to census (--repos owner/repo,...)"],
                                status="FAIL", fields={"ok": False}))
    source = GhGitHubSource(repos)
    results = run_census(source, repos)
    lines = ["# Lost-waits census (the reconciler's standing measurement)"]
    total_lost = 0
    for repo, data in results.items():
        total_lost += data["lost"]
        lines.append(f"{repo}: {data['lost']} lost of {data['open']} open ({data['carried']} carried)")
        for number, why in data["lost_detail"].items():
            lines.append(f"  #{number}: {why}")
    return _emit(ctx, Found(lines=lines, status="PASS",
                            fields={"lost_total": total_lost, "repos": len(repos)}))


def board_reconcile_cmd(ctx) -> tuple[str, dict]:
    """One run of the board-state reconciler (issue #1140): read
    the named repos' boards, compute the reconcile set and the
    flag set, and report them. Under --apply the reconcile set
    is acted and the flags posted — the separate, stated
    act boardstate.py states. Under --apply with a journal
    named (--deployment or --journal), the run also emits its
    flags into the journal as events and routes their signals
    (issue #1183, flagemit.py's stated form): emission is an
    act of the apply run, so a report run raises nothing
    anywhere. With a journal named, the grouping axis's flags
    are journal-carried and not posted (issue #1368), and the
    filing axis's flags ride the same carriage (issue #1413;
    the declarations forms, issues #1517 and #1564);
    a journal-carried flag named under --face-exception posts
    once as the human exception. Without a journal the faces
    carry every flag, as they did before the move."""
    repos = _split(getattr(ctx.args, "repos", ""))
    if not repos:
        return _emit(ctx, Found(lines=["name the repos to reconcile (--repos owner/repo,...)"],
                                status="FAIL", fields={"ok": False}))
    grace_hours = getattr(ctx.args, "grace_hours", None)
    grace = (float(grace_hours) if grace_hours is not None else 24.0) * 3600.0
    acts = GhBoardActs()

    def blocked_by_of(repo: str, number: int):
        try:
            return tuple(BlockerRef(n, s) for n, s in acts.blocked_by(repo, number))
        except Exception:
            return None  # an unread reading for this one issue, never a guessed empty

    def parent_of(repo: str, number: int):
        try:
            return acts.parent(repo, number)
        except Exception:
            return None  # an unread parent: the grouping axis claims no parentage

    def door_of(repo: str, record):
        try:
            return acts.door_reading(repo, record)
        except Exception:
            return None  # an unread door read: the grouping axis judges no door fact

    try:
        issues = read_board(GhGitHubSource(repos), blocked_by_of, repos,
                            parent_of, door_of)
    except Exception as exc:  # a board that cannot be read is a named unknown, never a zero
        return _emit(ctx, Found(lines=[f"a board read failed: {exc}"],
                                status="FAIL", fields={"ok": False}))
    plan = reconcile_board(issues, time.time(), grace)
    lines = plan_lines(plan)
    for repo in repos:
        note = acts.map_notes.get(repo)
        if note:
            lines.append(f"the grouping axis's door read did not stand "
                         f"for {repo}: {note}")
    fields = {
        "reconciled": len(plan.reconcile), "flagged": len(plan.flags),
        "standing": len(plan.standing), "skipped": len(plan.skipped),
        "applied": False, "emitted": 0,
    }
    if getattr(ctx.args, "apply", False):
        journal_named = (getattr(ctx.args, "deployment", None)
                         or getattr(ctx.args, "journal", None))
        exceptions = frozenset(
            part.strip() for part in
            (getattr(ctx.args, "face_exception", "") or "").split(",")
            if part.strip())
        lines.extend(apply_plan(
            plan, acts,
            journal_forms=(JOURNAL_FLAG_FORMS if journal_named
                           else frozenset()),
            face_exceptions=exceptions))
        fields["applied"] = True
        if journal_named:
            outcome = _emit_flag_events(ctx, plan)
            if isinstance(outcome, Found):
                return _emit(ctx, outcome)
            emit_lines, emit_fields = outcome
            lines.extend(emit_lines)
            fields.update(emit_fields)
    return _emit(ctx, Found(lines=lines, status="PASS", fields=fields))


def _emit_flag_events(ctx, plan) -> tuple[list[str], dict] | Found:
    """The apply run's emission half (issue #1183): append each
    newly raised flag's journal event and route its signals to
    the deployment's inbox, under the latch record. Returns the
    report lines and fields, or a Found refusal — a journal,
    desks record, or state the run cannot read is a named
    defect that refuses the emission, never a guessed one."""
    from ..flagemit import emit_flags, parse_board_desks
    from ..router import ListSink

    try:
        journal, config = _journal_for(ctx)
    except Exception as exc:
        return Found(lines=[f"the emission's journal cannot be opened: {exc}"],
                     status="FAIL", fields={"ok": False})
    desks: dict = {}
    desks_path = getattr(ctx.args, "desks", None)
    desks_record = None
    if desks_path:
        try:
            desks_record = json.loads(Path(desks_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            journal.close()
            return Found(lines=[f"the board-desks record at {desks_path} cannot be read: {exc}"],
                         status="FAIL", fields={"ok": False})
    elif isinstance(config.get("board_desks"), dict):
        desks_record = config["board_desks"]
    if desks_record is not None:
        try:
            desks = parse_board_desks(desks_record)
        except ValueError as exc:
            journal.close()
            return Found(lines=[f"the board-desks record does not parse: {exc}"],
                         status="FAIL", fields={"ok": False})
    deployment = getattr(ctx.args, "deployment", None)
    state_path = getattr(ctx.args, "state", None)
    if not state_path and deployment:
        state_path = str(Path(deployment) / "board-flag-state.json")
    if not state_path:
        state_path = str(Path(getattr(ctx.args, "journal")).with_suffix(".board-flag-state.json"))
    state: dict = {}
    if Path(state_path).is_file():
        try:
            state = json.loads(Path(state_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            state = {}  # a lost latch record re-opens episodes (flagemit.py's stated term)
    emission, next_state = emit_flags(plan, state, time.time(), desks)
    for event in emission.events:
        journal.append(event)
    inbox = getattr(ctx.args, "inbox", None) or config.get("inbox")
    if emission.signals and inbox:
        sink = ListSink(inbox)
        for signal in emission.signals:
            sink.emit(signal)
    Path(state_path).parent.mkdir(parents=True, exist_ok=True)
    Path(state_path).write_text(json.dumps(next_state, indent=1, sort_keys=True),
                                encoding="utf-8")
    journal.close()
    lines = []
    for key in emission.fired:
        lines.append(f"flag event fired: {key} — journaled and routed")
    for key in emission.latched:
        lines.append(f"flag latched: {key} — standing, silent this episode")
    for key in emission.cleared:
        lines.append(f"flag episode cleared: {key}")
    unnamed = sorted({flag.issue.repo for flag in plan.flags} - set(desks))
    for repo in unnamed:
        lines.append(f"board {repo} names no owning desk in the record — "
                     "its flags journal and route to the orchestrator alone")
    fields = {
        "emitted": len(emission.events), "latched": len(emission.latched),
        "episodes_cleared": len(emission.cleared),
        "signals": len(emission.signals), "flag_state": state_path,
    }
    return lines, fields
