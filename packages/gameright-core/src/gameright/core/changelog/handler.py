from __future__ import annotations
from pathlib import Path
from ..changelogpool import (
    BUMPS,
    ENTRY_RE,
    KINDS,
    Entry,
    EntryError,
    Version,
    apply_bump,
    declared_reset,
    declared_version,
    is_working_name,
    largest_bump,
    load_entries,
    next_version,
    parse_entry,
    parse_mode_declaration,
    parse_version,
    read_entries_toggle,
    read_mode,
)
from ..found import _gh_json, _git, _root, git_stand_down
from .headings import UNRELEASED_REL
from .assemble_action import _changelog_assemble
from .land_action import _changelog_land
from .next import _changelog_next
from .gitread import _git_text, _require_base_ref
from .check import check_changeset, standing_label_problems
from .weeklystanding import standing_weekly_problems
from .gather import gather_changeset


# --- the handler ------------------------------------------------------------


def _resolve_root(ctx) -> Path:
    """The tree to work on: found._root's resolution, shared with
    every tree command — explicit --root, else the project tree the
    working directory stands in, else a plain refusal.

    This resolver used to keep a private copy of the old rule: walk
    up from this file to the changelog layout, else a counted
    parent. For a pip-installed package the counted parent is the
    venv's site-packages — the same invented root as found._root's
    (issue #137) — so the copy is gone: one resolver, one rule."""
    return _root(ctx)


def _diff_text(root: Path, ctx) -> str | None:
    diff_arg = getattr(ctx.args, "diff", None)
    if diff_arg:
        path = Path(str(diff_arg))
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise EntryError(f"diff file {path} is not readable: {exc}") from None
    range_arg = getattr(ctx.args, "range", None)
    if range_arg:
        diff = _git_text(root, "diff", "--name-status", str(range_arg))
        if diff is None:
            # An explicitly given range git cannot read must not be
            # folded into "no change set given": the caller would run
            # the weaker local check and could report PASS for a check
            # that never ran.
            raise EntryError(
                f"git could not read the range {str(range_arg)!r} in {root}."
            )
        return diff
    return None


def changelog(ctx) -> tuple[str, dict]:
    """Handler for ``gameright doc changelog``: check / next / assemble."""
    action = str(getattr(ctx.args, "action", "") or "")
    root = _resolve_root(ctx)
    unreleased = root / UNRELEASED_REL

    if action == "next":
        return _changelog_next(ctx, root, unreleased)

    if action == "assemble":
        return _changelog_assemble(ctx, root, unreleased)

    if action == "land":
        return _changelog_land(ctx, root)

    # action == "check"
    try:
        diff_text = _diff_text(root, ctx)
        base_ref = getattr(ctx.args, "base_ref", None)
        if base_ref:
            # An explicitly given base ref must resolve in every
            # mode — in local mode nothing else ever looks at it.
            _require_base_ref(root, str(base_ref))
    except EntryError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"action": "check"}
    if diff_text is None:
        _derivation, mode_problem = read_mode(unreleased.parent)
        entries, problems = load_entries(unreleased, _derivation)
        if mode_problem:
            problems = [*problems, mode_problem]
        if _derivation == "labelled":
            # A landed tree is where a labelled repo's labels are
            # judged (issue #761): in flight they are provisional,
            # so the standing record answers for them here.
            problems = [*problems, *standing_label_problems(entries)]
        if _derivation == "weekly":
            # A landed tree is where a weekly repo's labels are
            # judged (issue #1994): in flight they are provisional,
            # so the standing record answers for them here.
            problems = [*problems, *standing_weekly_problems(entries)]
        for problem in problems:
            ctx.out.line(f"problem: {problem}")
        ctx.out.line(f"pending entries: {len(entries)} (all well-formed)"
                     if not problems else f"pending entries: {len(entries)}")
        return ("FAIL" if problems else "PASS"), {
            "action": "check",
            "mode": "local",
            "entries": len(entries),
        }
    try:
        cs = gather_changeset(root, diff_text, str(base_ref) if base_ref else None)
        verdict = check_changeset(cs)
    except EntryError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"action": "check"}
    if verdict.ok:
        ctx.out.line(f"change set ok ({verdict.mode})")
    if not cs.entries_required and verdict.mode == "entry":
        ctx.out.line(
            "note: this tree's changelog declaration stands "
            "entries: off — no entry is required of a change here "
            "(issue #1216)"
        )
    if verdict.migrated:
        ctx.out.line(
            f"note: {verdict.migrated} existing record(s) moved from the "
            "changelog's Unreleased section into entry files (migration, "
            "not new entries)"
        )
    if verdict.tolerated:
        ctx.out.line(
            f"note: {verdict.tolerated} pending "
            f"entr{'y is' if verdict.tolerated == 1 else 'ies are'} labelled "
            "for a later version — the next pool, which a release may "
            "leave pending (issue #152)"
        )
    if verdict.held:
        ctx.out.line(
            f"note: {verdict.held} pending "
            f"entr{'y is' if verdict.held == 1 else 'ies are'} held "
            "(ship: no) — the named release does not take them; they "
            "stand in the pool under their flag until the release "
            "they belong to takes them (issue #1212): "
            + ", ".join(verdict.held_names)
        )
    if verdict.assigned:
        if verdict.assigned_note is not None:
            ctx.out.line(
                f"note: {verdict.assigned} standing "
                f"entr{'y' if verdict.assigned == 1 else 'ies'} "
                f"renumbered — {verdict.assigned_note}"
            )
        else:
            ctx.out.line(
                f"note: {verdict.assigned} standing "
                f"entr{'y' if verdict.assigned == 1 else 'ies'} took the "
                "landing step's assignments — a pool assignment, judged "
                "against the planner's recomputation over the base chain "
                "(issue #857)"
            )
    for name, position in sorted(verdict.positions.items()):
        if is_working_name(name):
            ctx.out.line(
                f"{name}: versionless working entry — judged by its "
                f"position-to-be, {position}: the label the landing step "
                "assigns if the chain stands as read. The assignment is "
                "computed at landing, from the chain standing then."
            )
        else:
            ctx.out.line(
                f"{name}: provisional label — judged by its "
                f"position-to-be, {position}: the label the landing "
                "step assigns if the chain stands as read, whatever "
                "label the entry carries in flight. The assignment "
                "is computed at landing, from the chain standing then."
            )
    for problem in verdict.problems:
        ctx.out.line(f"problem: {problem}")
    for problem in cs.standing_problems:
        # The standing pool's health is a finding beside the
        # verdict, never a part of it (issue #872): the landed-tree
        # check (this command with no diff) is where it is judged.
        ctx.out.line(f"standing: {problem}")
    fields: dict = {"action": "check", "mode": verdict.mode, "derivation": cs.derivation}
    if cs.standing_problems:
        fields["standing_problems"] = len(cs.standing_problems)
    if verdict.positions:
        fields["positions"] = ",".join(
            f"{name}={position}"
            for name, position in sorted(verdict.positions.items())
        )
    if verdict.version is not None:
        fields["version"] = str(verdict.version)
    if verdict.ships is not None:
        fields["ships"] = "yes" if verdict.ships else "no"
    if verdict.tolerated:
        fields["tolerated"] = verdict.tolerated
    if verdict.held:
        fields["held"] = verdict.held
    if not cs.entries_required:
        fields["entries"] = "off"
    if verdict.assigned:
        fields["assigned"] = verdict.assigned
    return ("PASS" if verdict.ok else "FAIL"), fields
