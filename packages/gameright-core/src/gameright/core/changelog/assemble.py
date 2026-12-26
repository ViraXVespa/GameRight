from __future__ import annotations
from datetime import date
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
from .headings import CHANGELOG_REL, UNRELEASED_REL, _read_changelog, changelog_versions
from .links import _repo_slug
from .render import _split_link_block, ensure_unreleased, insert_section, render_link_block, render_section
from .versionfiles import _stamp_version_files
from .versions import base_from
from .gitread import git_tags


def _check_assemble_date(date_str: str) -> None:
    """Refuse an assemble date that is not a real YYYY-MM-DD calendar
    date: it is written verbatim into the permanent release heading
    (the headings version derivation reads back) in the same pass that
    deletes the entry files, so a garbage date would be baked into the
    record with no undo. The round-trip through ``date.isoformat``
    also refuses the shapes ``fromisoformat`` parses leniently
    (``20260101``, week dates, unpadded fields)."""
    try:
        parsed = date.fromisoformat(date_str)
    except ValueError:
        parsed = None
    if parsed is None or parsed.isoformat() != date_str:
        raise EntryError(
            f"assemble --date {date_str!r} is not a YYYY-MM-DD calendar "
            "date; nothing was assembled"
        )


def assemble(
    root: Path, date_str: str, *, version: Version, dry_run: bool = False
) -> tuple[Version, bool, int, str]:
    """Assemble the pending entries into a release under the version
    the releaser names.

    The name is the caller's input, never a derivation (the Author's
    ruling, 2026-12-18 — issue #1192): the entries feed the
    changelog's section, and the named version heads it, stamps the
    version files, and names the release. A ``reset:`` declaration
    among the entries is the pool-carried form of the same name and
    must agree with it — the release's name is stated once, in one
    place, or the assembly refuses, naming the disagreement.
    Returns (version, ships, entry_count, section_text). Raises
    EntryError when there is nothing well-formed to release. With
    ``dry_run`` the tree is left untouched.
    """
    _check_assemble_date(date_str)
    unreleased = root / UNRELEASED_REL
    derivation, mode_problem = read_mode(unreleased.parent)
    if mode_problem:
        raise EntryError(mode_problem)
    entries, problems = load_entries(unreleased, derivation)
    if problems:
        raise EntryError("; ".join(problems))
    if not entries:
        raise EntryError(f"no pending entries in {UNRELEASED_REL}/")
    unlabelled = [entry.name for entry in entries if entry.unlabelled]
    if unlabelled:
        raise EntryError(
            "a release assembles numbered entries, but the pool holds "
            f"versionless working entries: {', '.join(unlabelled)} — a "
            "working entry's number is assigned by its landing step "
            "(doc changelog land) before it merges; one standing in "
            "the pool was merged without it"
        )
    changelog_path = root / CHANGELOG_REL
    changelog_text = _read_changelog(changelog_path)
    base, _source = base_from(git_tags(root), changelog_text)
    reset = declared_reset(entries)
    if reset is not None and reset != version:
        raise EntryError(
            f"the pool declares a restart to {reset}, but the release "
            f"is named {version} — the release's name is stated once: "
            "name the declared target, or remove the declaration"
        )
    # A restart — a name below the standing base, or the target a
    # reset declares — redraws the version line, so its number may
    # already head a section of the superseded lineage's record;
    # any other name must be one the changelog does not carry yet.
    restart = reset is not None or (version.major, version.minor, version.patch) < (
        base.major, base.minor, base.patch,
    )
    if not restart and version in changelog_versions(changelog_text):
        raise EntryError(f"version {version} is already in CHANGELOG.md")
    section = render_section(version, entries, date_str)
    ships = any(entry.ship for entry in entries)
    if not dry_run:
        # The assembled file stands in Keep-a-Changelog form: the
        # Unreleased section heads it, and the compare-link block
        # at its foot is re-rendered whole from the headings the
        # file now carries (issue #850) — a tree whose repo slug
        # cannot be read keeps bracketed headings without links.
        new_text = insert_section(ensure_unreleased(changelog_text), section)
        slug = _repo_slug(root)
        if slug is not None:
            body, _defs = _split_link_block(new_text)
            new_text = (
                body.rstrip()
                + "\n\n"
                + render_link_block(
                    changelog_versions(body), slug, unreleased=True
                )
            )
        changelog_path.write_text(new_text, encoding="utf-8")
        for entry in entries:
            (unreleased / entry.name).unlink()
        _stamp_version_files(root, version)
    return version, ships, len(entries), section
