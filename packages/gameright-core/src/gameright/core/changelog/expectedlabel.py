from __future__ import annotations
from datetime import date
from ..changelogpool import (
    Entry,
    EntryError,
    Version,
    apply_bump,
    weekly_label,
)
from .versions import sequential_version


def chain_head(base: Version, pending: list[Entry]) -> Version:
    """Where a sequential chain stands before a new entry joins:
    the pending pool's own chain end, or the base when nothing
    pends. A pooled pool's labels all name its derived version,
    so the head is that version — the migration starting point."""
    head = sequential_version(pending)
    return head if head is not None else base


def expected_label(
    base: Version,
    pending: list[Entry],
    entry: Entry,
    *,
    mode: str = "sequential",
    epoch: date | None = None,
    today: date | None = None,
) -> Version:
    """The label a new entry must carry: in a sequential changelog,
    the standing chain head raised by the entry's own bump — or
    its declared reset target, which a restart entry names. In a
    weekly changelog (issue #1994) the label reads the calendar
    instead: the landing date's week under the declared epoch,
    and the count one past the week's standing counts, computed
    over ``pending`` — the chain as it stands when the entry
    lands. A weekly derivation without its epoch is a refusal,
    never a default."""
    if mode == "weekly":
        if epoch is None:
            raise EntryError(
                "a weekly derivation needs the repo's declared "
                "epoch (changelog/epoch); there is no default "
                "to derive from"
            )
        return weekly_label(epoch, today or date.today(), pending)
    if entry.reset is not None:
        return entry.reset
    return apply_bump(chain_head(base, pending), entry.bump)
