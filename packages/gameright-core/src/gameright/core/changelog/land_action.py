from __future__ import annotations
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


def _changelog_land(ctx, root) -> tuple[str, dict]:
    # The landing step (#655): its machinery lives in
    # changelogland — derivation's consumer at merge time —
    # and this branch is its surface: base ref required (the
    # assignment is only as sound as the live chain it reads),
    # steps printed as they were committed, dry run previewed.
    # Under the none posture it stands down by name (issue
    # #944): the landing reads the chain through git, and
    # there is no chain to read.
    down = git_stand_down(
        root, "The changelog landing",
        "the assignment of entry numbers from the chain at "
        "the base ref",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, {"action": "land", **down.fields}
    from ..changelogland import land, land_merged

    dry_run = bool(getattr(ctx.args, "dry_run", False))
    merged = bool(getattr(ctx.args, "merged", False))
    base_ref_arg = getattr(ctx.args, "base_ref", None)
    if merged:
        # The merge act (GR #2027): the assignment runs on the
        # merged tree and reads the merged chain from the tree
        # itself — a base ref does not stand with it, because
        # there is no second tree for the chain to be read
        # from. The weekly derivation's only landing form.
        if base_ref_arg:
            ctx.out.line(
                "land --merged reads the merged tree's own chain; "
                "--base-ref does not stand with it — the merged "
                "tree is the base"
            )
            return "FAIL", {"action": "land", "merged": "yes"}
        try:
            outcome = land_merged(root, dry_run=dry_run)
        except EntryError as exc:
            ctx.out.line(str(exc))
            return "FAIL", {"action": "land", "merged": "yes"}
        return _merged_outcome(ctx, outcome)
    if not base_ref_arg:
        ctx.out.line(
            "land needs --base-ref <ref>: the assignment is computed "
            "from the live chain at that ref — the base the change "
            "check judges against (origin/main in the landing loop)"
        )
        return "FAIL", {"action": "land"}
    try:
        outcome = land(root, str(base_ref_arg), dry_run=dry_run)
    except EntryError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"action": "land"}
    plan = outcome.plan
    for step in plan.steps:
        verb = "assign" if step.kind == "assign" else "correct"
        ctx.out.line(f"{verb}: {step.old_name} -> {step.new_name}")
    if plan.standing:
        ctx.out.line(
            f"{plan.standing} entr"
            f"{'y' if plan.standing == 1 else 'ies'} already "
            "carrying the chain's step — no rename"
        )
    fields = {
        "action": "land",
        "base_ref": str(base_ref_arg),
        "assigned": sum(1 for s in plan.steps if s.kind == "assign"),
        "corrected": sum(1 for s in plan.steps if s.kind == "correct"),
        "standing": plan.standing,
    }
    if not plan.steps:
        ctx.out.line("nothing to land: no entry awaits a number")
        return "PASS", fields
    if outcome.dry_run:
        ctx.out.line("(dry run — nothing written)")
        return "PASS", {**fields, "committed": "no"}
    ctx.out.line(
        f"landed {len(plan.steps)} "
        f"entr{'y' if len(plan.steps) == 1 else 'ies'} as one "
        "mechanical commit; the merge proceeds"
    )
    return "PASS", {**fields, "committed": "yes"}


def _merged_outcome(ctx, outcome) -> tuple[str, dict]:
    """Print a merge act's outcome: the assignments it made on
    the merged tree, or its standing when no versionless entry
    awaited a number. The act performs the assignment and only
    the assignment — no verdict rides it."""
    plan = outcome.plan
    for step in plan.steps:
        ctx.out.line(f"assign: {step.old_name} -> {step.new_name}")
    fields = {
        "action": "land",
        "merged": "yes",
        "assigned": len(plan.steps),
    }
    if not plan.steps:
        ctx.out.line(
            "nothing to assign: no versionless entry stands "
            "in the merged pool"
        )
        return "PASS", fields
    if outcome.dry_run:
        ctx.out.line("(dry run — nothing written)")
        return "PASS", {**fields, "committed": "no"}
    ctx.out.line(
        f"assigned {len(plan.steps)} "
        f"entr{'y' if len(plan.steps) == 1 else 'ies'} on the "
        "merged tree as one mechanical commit"
    )
    return "PASS", {**fields, "committed": "yes"}
