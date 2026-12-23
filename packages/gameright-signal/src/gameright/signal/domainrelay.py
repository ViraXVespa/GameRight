"""The relay (GR #1821): a parked worker asks, a desk
answers, the answer wakes it.

The Author's commission, verbatim (2026-12-22): "And,
now that that's done, we can do something fun. Instead
of having your workers despawn when they're confused,
we can create a simple relay table so your workers and
you can talk to one another when needed." The defect
it cures is the despawn-and-successor pattern: a seat
that stops mid-act is terminal, and its successor
re-pays its reads. A confused worker instead parks —
reachable, in its own context — and is answered where
it stands.

The exchange, on the settled layer's native machinery:

- **The ask is one call and one transaction.** A
  worker that hits something it cannot understand to
  continue fires the call (``gameright signal
  relay-ask``, over :meth:`RelayWriter.ask`): the
  entry written to ``relay_entries``, the worker's own
  row flagged with the entry's id
  (``workers.direction_relay_id`` — null at rest; the
  parked state derives from it standing non-null, in
  the claims idiom, and the read layer names the state
  ``direction_requested``, the Author's provisional
  name settled there), and the NOTIFY fired at commit
  on the relay's own channel (:data:`RELAY_CHANNEL`)
  with the entry as its key — never the record.
- **The wait is the call's second half.** The call
  then LISTENs on the channel and hangs — no polling
  anywhere in the path. On the wake it re-reads its
  entry, prints the answer to its own output as its
  return (the Author's refinement, 2026-12-22: "You
  can even have the response output directly to the
  console output so, in the workers perspective, it's
  a direct response from its call" — from the worker's
  side the call simply answers, like any call that
  took a while), and clears its flag in the act of
  resuming.
- **The answer is a write to the same row.** The desk
  side (``gameright signal relay-answer``, over
  :meth:`RelayWriter.answer`) writes the answer, its
  answerer, and its moment onto the entry; that write
  fires the NOTIFY that wakes the waiter, which reads
  the answer from the table. The desks' own notice of
  a standing ask rides the consumers' standing form:
  :class:`RelayDesk`, a wake-and-reread consumer on
  the relay channel, reading the open entries standing
  for its desk through the read layer's views.

**The answer's authority** (the desk's proposal,
standing uncorrected by the Author): an entry is
answerable by the worker its target names, by that
worker 's desk root, and by main — the house's main
seat, standing in the workers table under
:data:`MAIN_WORKER_NAME`. The set is enforced here, by
the answering worker's row; anyone else's answer is
refused in plain words. A desk closing an entry by
hand is the same write with the desk's closing words
as the answer — an answer-shaped write the waiter
reads, never a silent end.

**No outer bound stands in the machinery** (the
desk's proposal, standing uncorrected): a timeout
that despawns is the defect this build cures. A wait
ends by an answer, or by a desk's close. The two
platform limits the Author named stand as the wait's
re-enterable form, not as exceptions to it:

- **A cut call costs a re-attach, never the worker**
  (her MCP-timeout concern). The state lives in the
  row, not in the call: the ask is idempotent by relay
  id — and by the flag itself, so a re-fired ask that
  names no id attaches to the entry already standing
  under the worker's flag rather than writing a
  second. An answer that landed meanwhile returns
  immediately on the re-attach.
- **A restart costs a re-attach, never the exchange**
  (her VM-restart concern). The parked state survives
  the process: the worker's row still carries its
  flag, the read layer's prepared document still
  shows the parked worker, and the entry — the
  question, and the answer if one was written while
  the worker was down — stands in the table for its
  re-attach.

What stands here is the relay and its proofs only: no
live database is touched — the schema's application
to the standing database rides the deployment update
(the schema's and read layer's own ensure forms,
GR #1821's statements among them), and the first live
read after it must show a parked worker's flag and
entry in the prepared document, as the proof here
shows them on scratch. The draft's four open
questions stand open; this build settles none of
them.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field

from . import domainwake
from .domainconsume import WakeReread
from .domainwrite import DOMAIN_CHANNEL, domain_payload

#: The relay's own channel: the ask fires it at commit
#: with the entry as its key, the answer fires it the
#: same way — the desks' notice and the waiter's wake
#: are the one signal, read by each side for its own
#: rows.
RELAY_CHANNEL = "gameright_relay"

#: The house's main seat's worker name: the third
#: member of the answer's authority set, beside the
#: targeted worker and its desk root (the desk's
#: proposal on GR #1821's face, standing uncorrected).
MAIN_WORKER_NAME = "Main Chat"


def relay_payload(entry_id: int, key: str) -> str:
    """The relay channel's NOTIFY payload: the domain
    layer's denominated key form — the table, the
    entry's id, and the asking worker's name. A key,
    never the record: a woken side re-reads the row."""
    return domain_payload("relay_entries", entry_id, key)


class RelayRefusal(ValueError):
    """A relay act that cannot stand, in plain words:
    a worker or entry the table does not hold, an
    answer from outside the authority set, a resume
    over an unanswered entry. The act names what it
    cannot do rather than half-doing it."""


class RelayTimeout(TimeoutError):
    """A wait cut by its caller's bound — the
    platform's timeout, not the machinery's: the entry
    and the flag stand exactly as they stood, and the
    wait is re-entered by re-firing the ask against
    the same entry."""


@dataclass
class RelayEntry:
    """One exchange as it stands: the ask, its target,
    and — once written — the answer on the same row."""

    id: int
    from_worker_id: int
    from_worker_name: str
    target_worker_id: int
    target_worker_name: str
    message: str
    answer: str | None
    answered_by: int | None
    answered_by_name: str | None
    asked_at: object
    answered_at: object

    @property
    def open(self) -> bool:
        """The exchange stands unanswered."""
        return self.answered_at is None

    @classmethod
    def from_row(cls, row: dict) -> "RelayEntry":
        return cls(
            id=int(row["id"]),
            from_worker_id=int(row["from_worker_id"]),
            from_worker_name=str(row["from_worker_name"]),
            target_worker_id=int(row["target_worker_id"]),
            target_worker_name=str(row["target_worker_name"]),
            message=str(row["message"]),
            answer=row["answer"],
            answered_by=(
                int(row["answered_by"])
                if row["answered_by"] is not None else None
            ),
            answered_by_name=row["answered_by_name"],
            asked_at=row["asked_at"],
            answered_at=row["answered_at"],
        )


_ENTRY_SELECT = """
SELECT e.id, e.from_worker_id, f.name AS from_worker_name,
       e.target_worker_id, t.name AS target_worker_name,
       e.message, e.answer,
       e.answered_by, a.name AS answered_by_name,
       e.asked_at, e.answered_at
FROM relay_entries e
JOIN workers f ON f.id = e.from_worker_id
JOIN workers t ON t.id = e.target_worker_id
LEFT JOIN workers a ON a.id = e.answered_by
"""


def _dict_rows(db, sql, params=()):
    from psycopg.rows import dict_row

    with db.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def _worker_row(db, name: str) -> dict | None:
    rows = _dict_rows(
        db,
        "SELECT id, name, parent_id, direction_relay_id"
        " FROM workers WHERE name = %s ORDER BY id LIMIT 1",
        (str(name),),
    )
    return rows[0] if rows else None


def _root_id(db, worker_id: int) -> int:
    """The root of a worker's parentage chain: the
    desk the worker stands under (a desk is the
    workers table's root row)."""
    row = db.execute(
        """
        WITH RECURSIVE chain AS (
            SELECT id, parent_id FROM workers WHERE id = %s
            UNION ALL
            SELECT w.id, w.parent_id
            FROM chain c JOIN workers w ON w.id = c.parent_id
        )
        SELECT id FROM chain WHERE parent_id IS NULL
        """,
        (int(worker_id),),
    ).fetchone()
    return int(row[0])


class RelayWriter:
    """The relay's write side over one Postgres
    connection, in the write side's own discipline:
    each public method is one act's transaction — its
    writes, its notices fired inside the transaction
    (delivered at commit), and the commit itself; a
    failure rolls the whole act back. The connection
    is the caller's; this module stands no store of
    its own over it."""

    def __init__(self, db):
        self.db = db
        self._notices: list[tuple[str, str]] = []

    # -- the act's discipline --

    def _transact(self, body):
        self._notices = []
        try:
            result = body()
            for channel, payload in self._notices:
                self.db.execute(
                    "SELECT pg_notify(%s, %s)", (channel, payload))
            self.db.commit()
        except Exception:
            try:
                self.db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the original failure is the record
            raise
        finally:
            self._notices = []
        return result

    def _note_domain(self, table: str, row_id: int, key: str) -> None:
        self._notices.append(
            (DOMAIN_CHANNEL, domain_payload(table, row_id, key)))

    def _note_relay(self, entry: RelayEntry) -> None:
        self._notices.append(
            (RELAY_CHANNEL,
             relay_payload(entry.id, entry.from_worker_name)))

    def _note_wake(self, wake_id: int, key: str) -> None:
        """A wake row's notice, on the wake surface's
        own channel (GR #1855): fired here, inside the
        ask's transaction, delivered at its commit."""
        self._notices.append(
            (domainwake.WAKE_CHANNEL,
             domainwake.wake_payload(wake_id, key)))

    # -- reads --

    def entry(self, entry_id: int) -> RelayEntry | None:
        """One entry as it stands, or None where the
        table holds no such row."""
        rows = _dict_rows(
            self.db, _ENTRY_SELECT + " WHERE e.id = %s", (int(entry_id),))
        return RelayEntry.from_row(rows[0]) if rows else None

    def _entry(self, entry_id: int) -> RelayEntry:
        entry = self.entry(entry_id)
        if entry is None:
            raise RelayRefusal(
                f"no relay entry stands with id {int(entry_id)} — "
                "the ask that names it has no row to attach to")
        return entry

    def _worker(self, name: str) -> dict:
        row = _worker_row(self.db, name)
        if row is None:
            raise RelayRefusal(
                f"no worker stands named {name!r} — the relay "
                "speaks for workers the table holds")
        return row

    # -- the ask --

    def ask(self, from_worker: str, target_worker: str,
            message: str, *, relay_id: int | None = None) -> RelayEntry:
        """The ask, as one act: the entry written, the
        asker's flag set with the entry's id, the relay
        notice fired at commit.

        The ask is idempotent, in the re-enterable
        form the design states: naming a standing
        ``relay_id`` re-attaches to that entry (refused
        where the entry is another worker's); naming
        none while the asker's flag already stands
        attaches to the entry standing under the flag
        rather than writing a second. A re-attach
        against an answered entry returns it answered —
        the caller reads the answer immediately, as if
        the call had simply taken that long."""
        if relay_id is None and not str(message or "").strip():
            raise RelayRefusal(
                "the ask carries no message — a relay entry "
                "is the question, stated")

        def body() -> RelayEntry:
            asker = self._worker(from_worker)
            if relay_id is not None:
                entry = self._entry(relay_id)
                if entry.from_worker_id != int(asker["id"]):
                    raise RelayRefusal(
                        f"relay entry {entry.id} is not "
                        f"{from_worker}'s to re-attach — it stands "
                        f"asked by {entry.from_worker_name}")
                standing = asker["direction_relay_id"]
                if standing is not None and int(standing) != entry.id:
                    raise RelayRefusal(
                        f"{from_worker} already stands parked on "
                        f"relay entry {standing} — one worker, "
                        "one wait: the standing entry is the one "
                        "to re-attach to")
                if asker["direction_relay_id"] != entry.id:
                    self.db.execute(
                        "UPDATE workers SET direction_relay_id = %s"
                        " WHERE id = %s",
                        (entry.id, asker["id"]),
                    )
                    self._note_domain(
                        "workers", int(asker["id"]), str(asker["name"]))
                return entry
            standing = asker["direction_relay_id"]
            if standing is not None:
                return self._entry(int(standing))
            target = self._worker(target_worker)
            row = self.db.execute(
                "INSERT INTO relay_entries"
                " (from_worker_id, target_worker_id, message)"
                " VALUES (%s, %s, %s) RETURNING id",
                (asker["id"], target["id"], str(message)),
            ).fetchone()
            entry_id = int(row[0])
            self.db.execute(
                "UPDATE workers SET direction_relay_id = %s"
                " WHERE id = %s",
                (entry_id, asker["id"]),
            )
            entry = self._entry(entry_id)
            self._note_relay(entry)
            self._note_domain(
                "workers", int(asker["id"]), str(asker["name"]))
            # The wake surface's stopped class (GR
            # #1855): a worker standing parked on an
            # unanswered entry is a worker standing
            # stopped, and its wake row lands in the
            # ask's own transaction. A re-attach writes
            # no second row, as it writes no second
            # entry — the standing row is the record.
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_WORKER_STOPPED,
                f"{asker['name']} stands stopped, asking"
                f" {target['name']} through the relay",
                worker_id=int(asker["id"]), relay_id=entry.id,
                refs={"form": "relay",
                      "target": str(target["name"]),
                      "message": str(message)})
            self._note_wake(wake_id, str(asker["name"]))
            return entry

        return self._transact(body)

    # -- the answer --

    def _check_authority(self, entry: RelayEntry, answerer: dict) -> None:
        """The answer's authority set, enforced by the
        answering worker's row: the targeted worker,
        its desk root, and main."""
        answerer_id = int(answerer["id"])
        if answerer_id == entry.target_worker_id:
            return
        if answerer_id == _root_id(self.db, entry.target_worker_id):
            return
        if str(answerer["name"]) == MAIN_WORKER_NAME:
            return
        raise RelayRefusal(
            f"{answerer['name']} may not answer relay entry "
            f"{entry.id} — an entry is answerable by its target "
            f"({entry.target_worker_name}), by its target's desk "
            "root, and by main")

    def answer(self, entry_id: int, by_worker: str,
               answer: str) -> RelayEntry:
        """The answer, as one act: the answer, its
        answerer, and its moment written to the entry's
        row, the relay notice fired at commit — the
        write the waiter hangs on. A desk closing an
        entry by hand is this same write with the
        desk's closing words as the answer (see
        :meth:`close`). An entry that already stands
        answered refuses a second answer: an answer is
        a write that stands."""
        if not str(answer or "").strip():
            raise RelayRefusal(
                "the answer carries no text — an answer is "
                "the direction, stated")

        def body() -> RelayEntry:
            entry = self._entry(entry_id)
            if not entry.open:
                raise RelayRefusal(
                    f"relay entry {entry.id} already stands "
                    f"answered by {entry.answered_by_name} — "
                    "an answer is a write that stands")
            answerer = self._worker(by_worker)
            self._check_authority(entry, answerer)
            self.db.execute(
                "UPDATE relay_entries SET answer = %s,"
                " answered_by = %s, answered_at = now()"
                " WHERE id = %s",
                (str(answer), answerer["id"], entry.id),
            )
            answered = self._entry(entry.id)
            self._note_relay(answered)
            self._note_domain(
                "relay_entries", answered.id, answered.from_worker_name)
            return answered

        return self._transact(body)

    def close(self, entry_id: int, by_worker: str,
              note: str) -> RelayEntry:
        """A desk closing an entry by hand: the answer
        write with the desk's closing words as the
        answer, under the same authority. The waiter
        reads the close as its answer — a wait ends by
        a write it reads, never by silence."""
        return self.answer(entry_id, by_worker, note)

    # -- the resume --

    def resume(self, worker: str) -> RelayEntry:
        """The resume's act: the asker's flag cleared,
        in the act of resuming. The flag clears only on
        an answered entry — a resume over an unanswered
        entry refuses, naming the standing wait: the
        flag is the wait's standing state, and clearing
        it early would unpark the worker in the record
        while it still waits in the world."""

        def body() -> RelayEntry:
            row = self._worker(worker)
            flag = row["direction_relay_id"]
            if flag is None:
                raise RelayRefusal(
                    f"{worker} stands under no relay flag — "
                    "nothing to resume")
            entry = self._entry(int(flag))
            if entry.open:
                raise RelayRefusal(
                    f"relay entry {entry.id} still stands "
                    "unanswered — the wait stands, and the "
                    "flag clears only on an answer")
            self.db.execute(
                "UPDATE workers SET direction_relay_id = NULL"
                " WHERE id = %s",
                (row["id"],),
            )
            self._note_domain("workers", int(row["id"]), str(row["name"]))
            return entry

        return self._transact(body)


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
                continue  # not the denominated form: not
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
        # With no bound, notifies() blocks until a notice
        # lands; an exhausted generator with nothing read
        # simply re-enters the wait.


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
