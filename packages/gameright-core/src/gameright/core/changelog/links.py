from __future__ import annotations
import re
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
from .gitread import _git_text


UNRELEASED_HEADING = "## [Unreleased]"


# The link definitions a rendered changelog carries at its foot:
# one compare link per version heading (Keep-a-Changelog's form),
# plus the Unreleased link while the section stands. A definition
# line is `[<label>]: <url>`; the converter and the assembler
# keep the block current, in version order, Unreleased first.
_LINK_DEF_RE = re.compile(r"^\[([^\]]+)\]:\s*(\S+)\s*$")


def _repo_slug(root: Path) -> str | None:
    """The ``OWNER/REPO`` slug of the tree's origin remote, or None.

    Compare links are written against the tree's own remote: the
    URL is read from git's configuration of origin (an https or
    ssh github.com remote), never assumed. A tree whose remote
    cannot be read in that shape gets headings without links —
    the bracketed form stands either way.
    """
    url = _git_text(root, "remote", "get-url", "origin")
    if not url:
        return None
    match = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$", url.strip())
    if not match:
        return None
    return f"{match.group(1)}/{match.group(2)}"


def _compare_url(slug: str, base: Version | None, version: Version) -> str:
    """The compare link for one version heading: against the
    previous release's tag, or — for the line's first recorded
    release — against the tag itself (GitHub renders a lone tag's
    page for the compare path)."""
    if base is None:
        return f"https://github.com/{slug}/releases/tag/v{version}"
    return f"https://github.com/{slug}/compare/v{base}...v{version}"
