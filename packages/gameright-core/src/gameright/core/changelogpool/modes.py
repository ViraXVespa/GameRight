from __future__ import annotations
from pathlib import Path
from .entries import EntryError


# --- derivation modes -------------------------------------------------

MODES = ("sequential", "pooled", "labelled", "weekly")


DEFAULT_MODE = "sequential"


MODE_NAME = "mode"  # the declaration file, in the changelog folder


_MODE_SHAPE = (
    "'mode: sequential', 'mode: pooled', 'mode: labelled' "
    "or 'mode: weekly'"
)


def parse_mode_declaration(text: str) -> str:
    """The mode a ``changelog/mode`` declaration names.

    ``key: value`` lines in the entry-header shape: blank lines
    and ``#`` comments are free, exactly one line declares
    ``mode``. Anything else raises EntryError — an unreadable
    declaration refuses plainly, never derives as the default.
    """
    declared: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep or key.strip() != "mode":
            raise EntryError(
                f"changelog/mode: cannot read the line {line!r} — the "
                f"file holds one declaration line, one of {_MODE_SHAPE}"
            )
        if declared is not None:
            raise EntryError("changelog/mode declares the mode twice")
        declared = value.strip()
    if declared is None:
        raise EntryError(
            f"changelog/mode declares no mode: it must hold {_MODE_SHAPE}"
        )
    if declared not in MODES:
        raise EntryError(
            f"changelog/mode: mode must be one of {_MODE_SHAPE}, "
            f"not {declared!r}"
        )
    return declared


def read_mode(changelog_dir: Path) -> tuple[str, str | None]:
    """The derivation mode a changelog folder declares, as
    (mode, problem): no declaration file means the default, no
    problem; a file present but unreadable or malformed comes
    back as a problem string, so callers surface it instead of
    deriving silently."""
    path = changelog_dir / MODE_NAME
    if not path.is_file():
        return DEFAULT_MODE, None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return DEFAULT_MODE, f"changelog/mode is not readable: {exc}"
    try:
        return parse_mode_declaration(text), None
    except EntryError as exc:
        return DEFAULT_MODE, str(exc)


# --- the entries requirement (issue #1216) ------------------------------

ENTRIES_NAME = "entries"  # the declaration file, in the changelog folder


ENTRIES_VALUES = ("on", "off")


DEFAULT_ENTRIES = "on"


_ENTRIES_SHAPE = "'entries: on' or 'entries: off'"


def parse_entries_declaration(text: str) -> str:
    """The entries requirement a ``changelog/entries`` declaration
    names, in the mode declaration's grammar: ``key: value`` lines,
    blank lines and ``#`` comments free, exactly one line declaring
    ``entries``. Anything else raises EntryError — an unreadable
    declaration refuses plainly, never idles or enforces silently."""
    declared: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep or key.strip() != "entries":
            raise EntryError(
                f"changelog/entries: cannot read the line {line!r} — the "
                f"file holds one declaration line, {_ENTRIES_SHAPE}"
            )
        if declared is not None:
            raise EntryError("changelog/entries declares the requirement twice")
        declared = value.strip()
    if declared is None:
        raise EntryError(
            f"changelog/entries declares no requirement: it must hold "
            f"{_ENTRIES_SHAPE}"
        )
    if declared not in ENTRIES_VALUES:
        raise EntryError(
            f"changelog/entries: the requirement must be 'on' or "
            f"'off', not {declared!r}"
        )
    return declared


def read_entries_toggle(changelog_dir: Path) -> tuple[bool, str | None]:
    """Whether the changelog folder's declaration requires an
    entry of every change, as (required, problem): no declaration
    file means required, no problem — the standing form is the
    default a tree stands in until it records the other choice;
    a file present but unreadable or malformed comes back as a
    problem string with the requirement standing, so callers
    surface it instead of idling the gate on a broken read."""
    path = changelog_dir / ENTRIES_NAME
    if not path.is_file():
        return True, None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return True, f"changelog/entries is not readable: {exc}"
    try:
        return parse_entries_declaration(text) == DEFAULT_ENTRIES, None
    except EntryError as exc:
        return True, str(exc)
