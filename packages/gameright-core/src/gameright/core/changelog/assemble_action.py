from __future__ import annotations
from datetime import date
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
from .gitread import _git_text, git_tags
from .links import _repo_slug
from .assemble import assemble
from .versions import base_from, derive_version
from .reservation_verdict import reservation_verdict


def _changelog_assemble(ctx, root, unreleased) -> tuple[str, dict]:
    date_str = str(getattr(ctx.args, "date", "") or date.today().isoformat())
    dry_run = bool(getattr(ctx.args, "dry_run", False))
    # The version is the releaser's named input (issue #1192):
    # no name, no assembly — nothing is derived in its place.
    version_arg = str(getattr(ctx.args, "version", "") or "").strip()
    if not version_arg:
        ctx.out.line(
            "assemble names its version: --version M.m.p — the "
            "releaser names the version the release takes, and "
            "nothing is derived in its place (doc changelog next "
            "prints the pool's suggestion, as advice)"
        )
        return "FAIL", {"action": "assemble"}
    try:
        named_version = parse_version(version_arg)
    except EntryError:
        named_version = None
    if named_version is None:
        ctx.out.line(
            f"assemble --version {version_arg!r} is not a version "
            "(M.m.p); nothing was assembled"
        )
        return "FAIL", {"action": "assemble"}
    # The reserved-version guard (issue #1327): a reserved name
    # is judged before anything is computed or consumed — the
    # refusal leaves the pool and the changelog exactly as they
    # stood. An unreserved name passes with no lines and no
    # board read.
    refused, guard_lines = reservation_verdict(root, named_version)
    for guard_line in guard_lines:
        ctx.out.line(guard_line)
    if refused:
        return "FAIL", {
            "action": "assemble",
            "version": str(named_version),
            "reserved": "refused",
        }
    # The pool's suggestion, computed before the assembly
    # consumes the pool, so a name that departs from it can be
    # answered on the act's own face — as advice, never a stop.
    suggestion: Version | None = None
    try:
        _sugg_mode, _sugg_problem = read_mode(unreleased.parent)
        if not _sugg_problem:
            _sugg_entries, _sugg_problems = load_entries(
                unreleased, _sugg_mode
            )
            if not _sugg_problems and _sugg_entries:
                _sugg_text = (
                    _read_changelog(root / CHANGELOG_REL)
                    if (root / CHANGELOG_REL).is_file()
                    else ""
                )
                _sugg_base, _sugg_source = base_from(
                    git_tags(root), _sugg_text
                )
                suggestion = derive_version(
                    _sugg_base, _sugg_entries, _sugg_mode
                )
    except EntryError:
        suggestion = None
    try:
        version, ships, count, section = assemble(
            root, date_str, version=named_version, dry_run=dry_run
        )
    except EntryError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"action": "assemble"}
    except OSError as exc:
        ctx.out.line(f"assemble failed: {exc}")
        return "FAIL", {"action": "assemble"}
    ctx.out.extend(section.rstrip().splitlines())
    if _repo_slug(root) is None:
        origin_url = _git_text(root, "remote", "get-url", "origin")
        if origin_url:
            # The absent compare links are stated, never
            # silent (issue #944, from #945's census): the
            # slug derivation reads a github.com origin
            # only, so any other host's changelog stands
            # with bracketed headings and no links — and
            # says so here, on the assembling run's face.
            ctx.out.line(
                "compare links: none written — the tree's "
                f"origin ({origin_url.strip()}) is not a "
                "github.com remote, and compare links are a "
                "GitHub form; the bracketed headings stand "
                "without them."
            )
    if dry_run:
        ctx.out.line("(dry run — nothing written)")
    else:
        ctx.out.line(
            f"assembled {count} entr{'y' if count == 1 else 'ies'} into "
            f"CHANGELOG.md as {version}; entry files deleted"
        )
    ctx.out.line(f"version: {version} (named by the releaser)")
    if suggestion is not None and suggestion != version:
        ctx.out.line(
            f"suggestion: the pending pool's arithmetic proposes "
            f"{suggestion} — advice only; the release stands as named"
        )
    return "PASS", {
        "action": "assemble",
        "version": str(version),
        "ships": "yes" if ships else "no",
        "entries": count,
    }
