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
from .headings import CHANGELOG_REL, _read_changelog
from .gitread import _base_pool, git_tags
from .versions import _derivation_scope, _discover_base_ref, base_from, derive_version
from .reservations import load_reservations


def _changelog_next(ctx, root, unreleased) -> tuple[str, dict]:
    derivation, mode_problem = read_mode(unreleased.parent)
    entries, problems = load_entries(unreleased, derivation)
    if mode_problem:
        problems = [*problems, mode_problem]
    base_ref_arg = getattr(ctx.args, "base_ref", None)
    base_ref = str(base_ref_arg) if base_ref_arg else None
    standalone = False
    if base_ref is None:
        # No anchor named: discover the base the change check
        # judges against (#783) and derive from its pool, the
        # same batched base read — never from this tree's pool
        # alone while a chain stands at a remote this tree
        # only partially reads. A tree with no remote stands
        # alone and reads its own pool whole.
        base_ref, standalone, anchor_problem = _discover_base_ref(root)
        if anchor_problem:
            ctx.out.line(anchor_problem)
            return "FAIL", {"action": "next"}
    changelog_path = root / CHANGELOG_REL
    base_entries: list[Entry] = []
    own_entries: list[Entry] = []
    try:
        if base_ref:
            # Anchored derivation (#564): the pool and the base
            # are read from the ref — the same base the change
            # check judges a change set against — so a label
            # derived here is derived from the pool that will
            # judge it, not this tree's possibly stale copy.
            # This tree's own entries (an author's new one)
            # join the ref's pool by name.
            _names, base_entries, base_text, base_problems = _base_pool(
                root, base_ref
            )
            problems = [*problems, *base_problems]
            base, source = base_from(git_tags(root), base_text)
            standing = {entry.name for entry in base_entries}
            own_entries = [e for e in entries if e.name not in standing]
            entries = [*base_entries, *own_entries]
        else:
            text = _read_changelog(changelog_path) if changelog_path.is_file() else ""
            base, source = base_from(git_tags(root), text)
    except EntryError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"action": "next"}
    # The base's origin rides in the RESULT fields, not only in
    # the body line above: a base taken from the git tags (the
    # fresh-repo fallback) must be visible to a caller reading
    # only the verdict. The derivation's anchor — or its
    # absence — rides the same way (base_ref, #564): whether
    # the answer was derived against a ref's pool is a fact a
    # caller reading only the verdict must see.
    base_from_field = "tag" if source.startswith("tag ") else "changelog"
    version = derive_version(base, entries, derivation)
    if base_ref:
        ctx.out.line(f"base: {base} (from {source} at {base_ref})")
    else:
        ctx.out.line(f"base: {base} (from {source})")
    ctx.out.line(f"derivation: {derivation}")
    if base_ref:
        ctx.out.line(
            f"pending entries: {len(entries)} "
            f"({len(base_entries)} at {base_ref}, "
            f"{len(own_entries)} in this tree only)"
        )
    else:
        ctx.out.line(f"pending entries: {len(entries)}")
    ctx.out.line(_derivation_scope(derivation, base_ref, standalone))
    for problem in problems:
        ctx.out.line(f"problem: {problem}")
    if version is None:
        ctx.out.line("suggested next version: none (nothing pending)")
        return ("FAIL" if problems else "INFO"), {
            "action": "next",
            "base": str(base),
            "base_from": base_from_field,
            "base_ref": base_ref if base_ref else "none",
            "derivation": derivation,
            "version": "none",
        }
    ships = any(entry.ship for entry in entries)
    ctx.out.line(f"suggested next version: {version}")
    ctx.out.line(
        "advice only: the releaser names the version a release "
        "takes (doc changelog assemble --version); this suggestion "
        "names nothing and gates nothing"
    )
    # A suggestion that lands on a reserved version says so
    # (issue #1327): the pool's arithmetic proposing a reserved
    # name with only this line between the derivation and a cut
    # was the specimen the guard answers. Advice still — the
    # guard itself judges at assemble, on the board's evidence.
    _reservations, _res_problem = load_reservations(root)
    if not _res_problem:
        _match = next(
            (r for r in _reservations if r.version == version), None
        )
        if _match is not None:
            ctx.out.line(
                f"note: {version} stands reserved"
                + (f" — {_match.reason}" if _match.reason else "")
                + "; assemble will refuse it while its "
                "conditions stand unmet on the board"
            )
    ctx.out.line(f"ships: {'yes' if ships else 'no'}")
    return ("FAIL" if problems else "INFO"), {
        "action": "next",
        "base": str(base),
        "base_from": base_from_field,
        "base_ref": base_ref if base_ref else "none",
        "derivation": derivation,
        "version": str(version),
        "ships": "yes" if ships else "no",
    }
