from __future__ import annotations
from .. import domainwake
from ..domainwrite import DOMAIN_CHANNEL, domain_payload
from .vocabulary import MAIN_WORKER_NAME, RELAY_CHANNEL, RelayEntry, RelayRefusal, _ENTRY_SELECT, _dict_rows, _root_id, _worker_row, relay_payload
from .answers import RelayAnswers


class RelayWriter(RelayAnswers):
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
                    "SELECT record_notice(%s, %s)", (channel, payload))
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


    # -- the resume --
