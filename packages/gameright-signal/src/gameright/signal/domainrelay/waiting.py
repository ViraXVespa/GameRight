from __future__ import annotations
import json
import time
from dataclasses import dataclass, field
from ..domainconsume import WakeReread
from .vocabulary import RELAY_CHANNEL, RelayEntry, RelayRefusal, RelayTimeout, _dict_rows, _root_id, _worker_row
from .writer import RelayWriter


def settle_answered(writer: RelayWriter, asker: str,
            entry: RelayEntry) -> RelayEntry:
    """The resume on an answered entry, in its tolerant
    form: the flag clears where it still names this
    entry (the ordinary wake), and an entry whose flag
    already cleared — a re-attach after the resume
    landed — simply returns."""
    row = _worker_row(writer.db, asker)
    if row is not None and row["direction_relay_id"] == entry.id:
        return writer.resume(asker)
    return entry


def wait_for_answer(listen_db, db, entry_id: int, asker: str,
                    *, timeout: float | None = None) -> RelayEntry:
    """The wait: the ask call's second half. LISTEN on
    the relay channel, re-read the entry, and hang
    until the answer's write wakes the wait — then
    clear the asker's flag in the act of resuming and
    return the answered entry, whose answer the caller
    prints as the call's own return.

    No polling stands in the path: the connection
    blocks on the channel, and the entry is re-read
    only at the start (an answer may have landed
    before the LISTEN stood) and on a notice naming
    this entry. ``timeout`` is the caller's bound —
    the platform's, not the machinery's: reaching it
    raises :class:`RelayTimeout` with the entry and
    the flag standing exactly as they stood, and the
    wait is re-entered by re-firing the ask.

    The listening connection is the caller's, stood in
    autocommit here — listening lives outside
    transactions. The acting connection (``db``) is
    separate, as the consumers keep theirs."""
    writer = RelayWriter(db)
    entry = writer.entry(entry_id)
    if entry is None:
        raise RelayRefusal(
            f"no relay entry stands with id {int(entry_id)} — "
            "the wait has no row to hang on")
    if not entry.open:
        return settle_answered(writer, asker, entry)
    listen_db.autocommit = True
    listen_db.execute(f"LISTEN {RELAY_CHANNEL}")
    entry = writer.entry(entry_id)
    if entry is not None and not entry.open:
        return settle_answered(writer, asker, entry)
    deadline = None if timeout is None else time.monotonic() + timeout
    while True:
        wait = None
        if deadline is not None:
            wait = deadline - time.monotonic()
            if wait <= 0:
                raise RelayTimeout(
                    f"the wait on relay entry {entry_id} was cut "
                    f"at its bound — the entry and {asker}'s flag "
                    "stand as they stood; re-fire the ask against "
                    f"the entry to re-attach")
        for notice in listen_db.notifies(timeout=wait):
            if deadline is not None and time.monotonic() >= deadline:
                break
            try:
                payload = json.loads(notice.payload)
            except (ValueError, TypeError):
                continue  # not the stated form: not
                # this wait's signal — the consumers name
                # their dead letters; a wait just hangs on
            if payload.get("table") != "relay_entries":
                continue
            if int(payload.get("id", -1)) != int(entry_id):
                continue
            entry = writer.entry(entry_id)
            if entry is not None and not entry.open:
                return settle_answered(writer, asker, entry)
        if deadline is not None and time.monotonic() >= deadline:
            raise RelayTimeout(
                f"the wait on relay entry {entry_id} was cut "
                f"at its bound — the entry and {asker}'s flag "
                "stand as they stood; re-fire the ask against "
                f"the entry to re-attach")
        if deadline is not None:
            continue


@dataclass
class RelayDeskResult:
    """One desk cycle's record: the open entries
    standing for the desk (each the ask a desk seat
    answers), and the wake's dead letters."""

    entries: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


class RelayDesk(WakeReread):
    """The desks' side, in the consumers' standing
    form: a wake-and-reread consumer on the relay
    channel. A wake re-reads the open entries standing
    for the desk — the entries whose target is the
    desk's own root row, and the entries whose target
    stands under it — through the read layer's views,
    and the cycle's result names them. Answering is
    the desk seat's own act, over
    :meth:`RelayWriter.answer`; this consumer carries
    the notice, never the answer."""

    CHANNELS = (RELAY_CHANNEL,)

    def __init__(self, listener_db, db, desk_worker: str):
        super().__init__(listener_db, db)
        row = _worker_row(db, desk_worker)
        if row is None:
            raise RelayRefusal(
                f"no worker stands named {desk_worker!r} — a "
                "relay desk stands for a root the table holds")
        self.desk_worker = str(desk_worker)
        self.desk_id = _root_id(db, int(row["id"]))

    def _act(self, notices, dead):
        rows = _dict_rows(
            self.db,
            """
            SELECT e.* FROM standing_relay_entries e
            WHERE e.open AND (
                e.target_worker_id = %s
                OR e.target_worker_id IN (
                    SELECT id FROM standing_workers
                    WHERE desk_id = %s))
            ORDER BY e.asked_at, e.id
            """,
            (self.desk_id, self.desk_id),
        )
        return RelayDeskResult(
            entries=[RelayEntry.from_row(row) for row in rows],
            dead_letters=list(dead),
        )
