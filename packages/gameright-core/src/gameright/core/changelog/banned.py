from __future__ import annotations
import re
import tomllib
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
from ..doclayout import tree_path


#: One declared banned class, as the correction judgment
#: reads it: the class's needles (the banned family's
#: fragments, joined and lowered, as the census's own
#: loader assembles them) and its declared replacements
#: — the plain forms a census correction puts in a
#: banned word's place.
BannedClass = tuple[tuple[str, ...], tuple[str, ...]]


def _load_banned_classes(root: Path) -> tuple[BannedClass, ...]:
    """The tree's declared banned classes, read from
    ``design/word-ban.toml`` — the census's own
    declaration (issue #1900), read here for the one
    judgment this check borrows from it: whether a
    standing entry's correction is a census correction.
    A tree with no declaration, or one this read cannot
    parse, declares no classes and the judgment never
    applies: the census's own check owns the
    declaration's validity, and this read never refuses
    over it."""
    path = tree_path(root, 'design') / "word-ban.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return ()
    classes: list[BannedClass] = []
    for raw in data.get("class", []):
        if not isinstance(raw, dict):
            continue
        needles: list[str] = []
        for needle in raw.get("needles", []):
            if isinstance(needle, str):
                needles.append(needle.lower())
            elif isinstance(needle, list):
                needles.append(
                    "".join(str(part) for part in needle).lower())
        replacements = tuple(
            str(word).lower() for word in raw.get("replacements", []))
        if needles:
            classes.append((tuple(needles), replacements))
    return tuple(classes)


def _census_tokens(summary: str, classes: tuple[BannedClass, ...]) -> list[str]:
    """A summary's tokens under the census judgment:
    word tokens lowered, minus every token carrying a
    declared needle and every declared replacement —
    the vocabulary a census correction is allowed to
    move. What remains must stand identical between a
    base entry and its correction, token for token, or
    the correction moved more than the banned words."""
    needles = [n for needles_, _ in classes for n in needles_]
    replacements = {w for _, words in classes for w in words}
    tokens: list[str] = []
    for token in re.findall(r"[a-z0-9]+", summary.lower()):
        if any(needle in token for needle in needles):
            continue
        if token in replacements:
            continue
        tokens.append(token)
    return tokens


def _census_only_correction(
    base_entry: Entry, entry: Entry, classes: tuple[BannedClass, ...]
) -> bool:
    """True when a corrected entry differs from its base
    read only by a declared banned class's census: every
    declaration stands identical (the format-only test's
    field discipline, the summary apart), the corrected
    summary carries no needle, and the two summaries'
    remaining tokens stand identical — the correction
    replaced the banned words with the class's declared
    plain forms and moved nothing else. Verified against
    the base side's own parse and the tree's own
    declaration, never claimed — the same discipline as
    the format-only carve-out it stands beside (a
    tree-wide census, issue #1900, is the same species
    as the kind: classification's tree-wide migration:
    the record being brought under a standing ruling,
    not the change's own entry)."""
    if not classes:
        return False
    if not (
        entry.bump == base_entry.bump
        and entry.ship == base_entry.ship
        and entry.reset == base_entry.reset
        and entry.label == base_entry.label
        and (base_entry.kind is None or entry.kind == base_entry.kind)
    ):
        return False
    needles = [n for needles_, _ in classes for n in needles_]
    if any(needle in entry.summary.lower() for needle in needles):
        return False
    return _census_tokens(base_entry.summary, classes) == _census_tokens(
        entry.summary, classes
    )
