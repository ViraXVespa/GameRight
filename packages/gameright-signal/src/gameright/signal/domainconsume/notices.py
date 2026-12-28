from __future__ import annotations

"""The three standing consumers, re-homed — each
disposition from GR #1725's record re-stated against
this build (the full record stands on GR #1768's
face):
"""
import json
from dataclasses import dataclass, field
from .. import (claiming, domainassign, domainorder,
               domainshadow, domainwake)
from ..domainwrite import DOMAIN_CHANNEL, domain_payload


#: The design's channels the consumers stand on: the
#: state-change channel and the claims channel, as the
#: write side fires them.
DOMAIN = DOMAIN_CHANNEL


CLAIMS = claiming.CLAIMS_CHANNEL


class BoardRouteRefused(Exception):
    """A recipient derivation yielded an empty desk: the
    movement is named, the join that produced it is
    named, and no delivery is written. An empty
    recipient is a defect in the pass, never a delivery
    (GR #1598, carried into this layer whole)."""


@dataclass
class Notice:
    """One notice as it landed: its channel and its
    payload read in the stated form — a key naming
    a table and a row, or a claim movement naming its
    issue, worker, and action."""

    channel: str
    payload: dict


@dataclass
class DeadLetter:
    """A notice that could not be read in the
    stated form: its channel, its raw payload, and
    the ground it failed on. Named in the cycle's
    result, never silently skipped."""

    channel: str
    raw: str
    ground: str


class NoticeListener:
    """The wake's standing form: a listener on the
    design's channels, gathering the notices a burst
    leaves standing into one pending set.

    The listener owns its connection and stands it in
    autocommit — listening lives outside transactions,
    as the read layer's refresher stands. The acting
    connection is the consumer's own, separate: a cycle
    is one transaction over the acting connection, and
    the listener's connection never carries it."""

    def __init__(self, db, channels):
        db.autocommit = True
        self.db = db
        self.channels = tuple(channels)
        self._pending: list = []

    def listen(self) -> None:
        """Stand the listener on its channels."""
        for channel in self.channels:
            self.db.execute(f"LISTEN {channel}")

    def poll(self, timeout: float = 0.0) -> list:
        """Collect the notices standing on the channels,
        waiting up to ``timeout`` seconds for the first:
        the readable ones join the pending set, the
        unreadable ones stand as dead letters, and both
        stand returned as they gathered."""
        gathered = []
        for notice in self.db.notifies(timeout=timeout):
            try:
                payload = json.loads(notice.payload)
                if not isinstance(payload, dict):
                    raise ValueError("the payload is not an object")
            except (ValueError, TypeError) as exc:
                item = DeadLetter(
                    notice.channel, str(notice.payload), str(exc))
                gathered.append(item)
                self._pending.append(item)
                continue
            item = Notice(notice.channel, payload)
            gathered.append(item)
            self._pending.append(item)
        return gathered

    @property
    def pending(self) -> list:
        """The notices standing unacted."""
        return list(self._pending)

    def take_pending(self) -> list:
        """Take the standing notices whole: the cycle
        acts on exactly the ground the wake gathered."""
        taken, self._pending = self._pending, []
        return taken


class WakeReread:
    """One consumer's cycle discipline, shared: poll
    for the wake, and run one cycle over exactly the
    notices standing pending — or nothing, when silence
    stands. A consumer with nothing pending does
    nothing: no read, no write, no record."""

    CHANNELS: tuple = ()

    #: The consumer's declared connection name
    #: (GR #1692): both of its standing connections
    #: carry it as their application_name, so the
    #: consumer's standing count is a server-side
    #: read and the read layer's bound branch can
    #: picture it standing over its bound. Each
    #: consumer class declares its own, in
    #: domainconn's form.
    CONNECTION_NAME: str = ""

    def __init__(self, listener_db, db):
        self.listener = NoticeListener(listener_db, self.CHANNELS)
        self.db = db

    def listen(self) -> None:
        """Stand the listener — and name the
        consumer's two connections first (GR #1692,
        domainconn's form): the naming stands
        outside any cycle's transaction, committed
        in the act, so the name is each session's
        standing value from the consumer's first
        moment."""
        from ..domainconn import name_connection

        name_connection(self.listener.db,
                        self.CONNECTION_NAME)
        name_connection(self.db, self.CONNECTION_NAME)
        self.listener.listen()

    def poll(self, timeout: float = 0.0) -> list:
        return self.listener.poll(timeout=timeout)

    def run_pending(self):
        """Run one cycle over the standing notices, if
        any stand: the cycle's result, or None when no
        notice has landed since the last cycle. The
        cycle is handed the wake's readable notices and
        its dead letters apart, so each result names the
        letters it passed.

        The cycle's transaction discipline stands here,
        at the framework's boundary (GR #2210): the
        cycle's reads and writes run over the acting
        connection, and the boundary closes the
        transaction the cycle leaves standing — a
        commit on the cycle's completion, a rollback
        where it fails — so no consumer the framework
        carries can hold a transaction open across its
        wait for the next wake. The form this cures: a
        cycle's reads opened a transaction nothing
        closed — a disposal committed only where a
        disposal landed inside the cycle — so a cycle
        that acted on nothing left its whole read
        standing, share locks and all, for the whole
        of its idle, and the schema adoption's changed
        statements waited behind it past every bound.
        A consumer whose act already keeps the form by
        hand (the _transact wrap, a per-write commit)
        meets a boundary close that opens nothing: it
        closes only what the cycle left standing — the
        tail read after a cycle's last inside commit,
        and the whole read of a cycle that wrote
        nothing."""
        if not self.listener.pending:
            return None
        items = self.listener.take_pending()
        notices = [n for n in items if isinstance(n, Notice)]
        dead = [n for n in items if isinstance(n, DeadLetter)]
        try:
            result = self._act(notices, dead)
        except Exception:
            try:
                self.db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the original failure is the
                # record
            raise
        self.db.commit()
        return result

    def _act(self, notices, dead):  # pragma: no cover - the form
        raise NotImplementedError

    # -- the acting connection's discipline --

    def _transact(self, body):
        try:
            result = body()
            self.db.commit()
            return result
        except Exception:
            try:
                self.db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the original failure is the
                # record
            raise

    def _rows(self, sql, params=()):
        # A unit double yields dict rows itself and does not
        # install the database driver. A real connection does,
        # and the factory is what makes its rows dicts.
        try:
            from psycopg.rows import dict_row
        except ModuleNotFoundError:
            dict_row = None
        kwargs = {} if dict_row is None else {"row_factory": dict_row}
        with self.db.cursor(**kwargs) as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    def _row(self, sql, params=()):
        rows = self._rows(sql, params)
        return rows[0] if rows else None
