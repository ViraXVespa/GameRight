from __future__ import annotations
from datetime import date
from pathlib import Path
from .entries import Entry, EntryError, Version


# --- the weekly epoch (issue #1994) -------------------------------------

EPOCH_NAME = "epoch"  # the declaration file, in the changelog folder
_EPOCH_SHAPE = "'epoch: YYYY-MM-DD'"


def parse_epoch_declaration(text: str) -> date:
    """The epoch a ``changelog/epoch`` declaration names, in the
    mode declaration's grammar: ``key: value`` lines, blank lines
    and ``#`` comments free, exactly one line declaring ``epoch``,
    its value an ISO calendar date — the first day of week 1 in
    a weekly pool. Anything else raises EntryError — an unreadable
    declaration refuses plainly, never derives from a default."""
    declared: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep or key.strip() != "epoch":
            raise EntryError(
                f"changelog/epoch: cannot read the line {line!r} — "
                f"the file holds one declaration line, {_EPOCH_SHAPE}"
            )
        if declared is not None:
            raise EntryError("changelog/epoch declares the epoch twice")
        declared = value.strip()
    if declared is None:
        raise EntryError(
            f"changelog/epoch declares no epoch: it must hold "
            f"{_EPOCH_SHAPE}"
        )
    try:
        return date.fromisoformat(declared)
    except ValueError:
        raise EntryError(
            f"changelog/epoch: the epoch must be a calendar date "
            f"({_EPOCH_SHAPE}), not {declared!r}"
        ) from None


def read_epoch(changelog_dir: Path) -> tuple[date | None, str | None]:
    """The epoch a changelog folder declares, as (epoch, problem).

    Only the weekly mode reads it, and the weekly scheme has no
    epoch to fall back to: no declaration file, or one present
    but unreadable or malformed, comes back as a problem string,
    so callers surface it instead of deriving silently."""
    path = changelog_dir / EPOCH_NAME
    if not path.is_file():
        return None, (
            "changelog/epoch declares no epoch: the weekly mode "
            f"reads its week 1 from {_EPOCH_SHAPE} in that file, "
            "and there is no default to derive from"
        )
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return None, f"changelog/epoch is not readable: {exc}"
    try:
        return parse_epoch_declaration(text), None
    except EntryError as exc:
        return None, str(exc)


def week_number(epoch: date, day: date) -> int:
    """The weekly scheme's week containing ``day``: week 1 is the
    seven-day span beginning on the epoch, each later week the
    next span. A day before the epoch stands outside the scheme
    and raises EntryError — the scheme names no week for it."""
    delta = (day - epoch).days
    if delta < 0:
        raise EntryError(
            f"{day} stands before the weekly epoch {epoch} — the "
            "scheme names no week for a landing before its week 1"
        )
    return delta // 7 + 1


def weekly_label(epoch: date, day: date, pending: list[Entry]) -> Version:
    """The label a landing on ``day`` takes in a weekly pool:
    ``0.<week>.<count>``, the count one past the highest count
    standing in that week among ``pending`` (the chain as it
    stands when the entry lands), 1 when the week stands empty.
    Only scheme labels count — a standing label outside the
    scheme (a non-zero major) is the standing judgement's to
    name, never the assignment's to build on."""
    week = week_number(epoch, day)
    counts = [
        entry.label.patch
        for entry in pending
        if entry.label is not None
        and entry.label.major == 0
        and entry.label.minor == week
    ]
    return Version(0, week, max(counts, default=0) + 1)
