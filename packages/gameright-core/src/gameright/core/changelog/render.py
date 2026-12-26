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
from .links import UNRELEASED_HEADING, _LINK_DEF_RE, _compare_url
from .headings import _heading_version


def render_section(version: Version, entries: list[Entry], date_str: str) -> str:
    """The CHANGELOG.md section for a release, in Keep-a-Changelog
    form (issue #850): a bracketed, dated heading — its compare
    link is a reference, defined in the file's link block (see
    ``render_link_block``) — and the entries grouped under the
    six categories, in the categories' standing order, filename
    order within a group. An entry carrying no category cannot
    be rendered honestly and refuses: classification is its
    remedy.
    """
    for entry in entries:
        if entry.kind is None:
            raise EntryError(
                f"{entry.name}: the entry declares no 'kind:' — the "
                "assembled file groups entries under their Keep-a-"
                "Changelog category, so an unclassified entry cannot "
                "be assembled. Classify it (added, changed, "
                "deprecated, removed, fixed, security) and re-run"
            )
    lines = [f"## [{version}] - {date_str}", ""]
    for kind in KINDS:
        group = sorted(
            (entry for entry in entries if entry.kind == kind),
            key=lambda e: e.name,
        )
        if not group:
            continue
        lines.append(f"### {kind.capitalize()}")
        lines.append("")
        for entry in group:
            summary_lines = entry.summary.splitlines()
            lines.append(f"- {summary_lines[0]}")
            for extra in summary_lines[1:]:
                lines.append(f"  {extra}" if extra.strip() else "")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_link_block(
    versions: list[Version], slug: str, *, unreleased: bool = False
) -> str:
    """The compare-link definitions for a whole changelog, in
    standing order: the Unreleased link first (while the section
    stands), then each version against its predecessor, the
    oldest against its own tag. ``versions`` is newest-first,
    the order the file's headings stand in. A version heading
    repeated by a version-line restart (the superseded lineage's
    record lower in the file) defines once — the newest section
    carries the link; the older record's heading stands as
    history, unrewritten."""
    distinct: list[Version] = []
    for version in versions:
        if version not in distinct:
            distinct.append(version)
    lines: list[str] = []
    if unreleased and distinct:
        lines.append(
            f"[Unreleased]: https://github.com/{slug}"
            f"/compare/v{distinct[0]}...HEAD"
        )
    for index, version in enumerate(distinct):
        base = distinct[index + 1] if index + 1 < len(distinct) else None
        lines.append(f"[{version}]: {_compare_url(slug, base, version)}")
    return "\n".join(lines) + "\n" if lines else ""


def _split_link_block(text: str) -> tuple[str, dict[str, str]]:
    """Split a changelog into (body, link definitions): the
    trailing block of ``[label]: url`` lines at the file's foot
    is the link block; everything above it is the body. A file
    whose foot carries no definitions returns an empty mapping.
    """
    lines = text.rstrip().splitlines()
    defs: dict[str, str] = {}
    while lines:
        match = _LINK_DEF_RE.match(lines[-1])
        if not match:
            break
        defs[match.group(1)] = match.group(2)
        lines.pop()
    return "\n".join(lines).rstrip() + "\n", defs


def ensure_unreleased(changelog_text: str) -> str:
    """The changelog text carrying its ``## [Unreleased]`` section.

    The section stands above the newest version heading (or at
    the end of a changelog with no version heading yet), empty:
    pending changes live in the entry files, and the section is
    the assembled file's standing promise of where they land.
    A text already carrying the heading stands unchanged.
    """
    if any(
        line.strip() == UNRELEASED_HEADING
        for line in changelog_text.splitlines()
    ):
        return changelog_text
    offset = 0
    for line in changelog_text.splitlines(keepends=True):
        if _heading_version(line) is not None:
            head = changelog_text[:offset]
            tail = changelog_text[offset:]
            return head.rstrip() + "\n\n" + UNRELEASED_HEADING + "\n\n" + tail
        offset += len(line)
    return changelog_text.rstrip() + "\n\n" + UNRELEASED_HEADING + "\n"


def insert_section(changelog_text: str, section: str) -> str:
    """Insert a release section before the newest existing version section.

    The newest version section is the first heading any recognized
    shape parses — on a Keep-a-Changelog file that is the newest
    bracketed heading, so the new section lands above it rather than
    appended below the old record. The ``## [Unreleased]`` section
    stands above the insertion point and stays there: the new
    section lands under it. Only a changelog with no version
    heading at all gets its first section appended at the end.
    """
    offset = 0
    for line in changelog_text.splitlines(keepends=True):
        if _heading_version(line) is not None:
            head = changelog_text[:offset]
            tail = changelog_text[offset:]
            return head.rstrip() + "\n\n" + section + "\n" + tail
        offset += len(line)
    return changelog_text.rstrip() + "\n\n" + section
