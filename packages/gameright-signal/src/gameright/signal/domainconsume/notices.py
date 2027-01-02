from __future__ import annotations

"""The three standing consumers, re-homed — each
disposition from GR #1725's record re-stated against
this build (the full record stands on GR #1768's
face):
"""
import json
import time
from dataclasses import dataclass, field
from .. import (domainassign, domainorder,
               domainshadow, domainwake)
from ..domainwrite import CLAIMS_CHANNEL, DOMAIN_CHANNEL, domain_payload


#: The design's channels the consumers stand on: the
#: state-change channel and the claims channel, as the
#: write side fires them.
DOMAIN = DOMAIN_CHANNEL


CLAIMS = CLAIMS_CHANNEL


#: The design schema's own change channel (GR #3011):
#: the design corpus's write faces fire it — its
#: statements and sections triggers — with a key
#: payload naming the piece and the statement. The
#: Document worker stands on it (GR #3032); the
#: channel's name is the design schema's own, stated
#: here beside the domain layer's pair.
DESIGN = "gameright_design"


#: The state schema's own change channel (GR #3072;
#: statement 112): State's writes on the editable
#: areas fire it — the trigger standing on
#: state.editable_areas — with a key payload naming
#: the area alone. The area wake stands on it
#: (GR #3145): a consumer seated on one area, its
#: seating in its own configuration, waking on that
#: area's change with the account read whole in its
#: packet. The divergence cycle stands on it beside
#: the design channel (GR #3146): a state write is
#: one of the two firings a divergence can open
#: under. The channel's name is the state schema's
#: own, stated here beside the design schema's.
STATE = "gameright_state"


#: The state schema's course channel (GR #3147;
#: statement 112): the working state's writes fire
#: it — in the write faces themselves, through the
#: state schema's one recording function — with a
#: key payload naming the course alone, and at a
#: closure the successor's key beside it (the
#: family's one bounded exception). The course wake
#: stands on it (GR #3147): a consumer seated on one
#: course, its seating in its own configuration,
#: waking on that course's plan-advancing
#: transitions with the course's list composed at
#: the asking in its packet. The channel's name is
#: the working state's own species, stated here
#: beside the state schema's area channel.
COURSE = "gameright_course"


class BoardRouteRefused(Exception):
    """A recipient derivation yielded an empty desk: the
    movement is named, the join that produced it is
    named, and no delivery is written. An empty
    recipient is a defect in the pass, never a delivery
    (GR #1598, carried into this layer whole)."""


class ConnectionRestandFailed(Exception):
    """A lost connection's re-stand failed, or stands
    backed off: the failure names itself and the
    cadence the next attempt stands at, so the log a
    runner keeps carries the state at that cadence
    rather than a failure every wake (GR #2443)."""


def _connection_lost(db, exc) -> bool:
    """Whether a failure stands on a lost connection:
    the connection itself reports closed, or the
    failure is the driver's own lost-connection kind.
    Read by duck type — the framework carries unit
    doubles that install no driver."""
    if getattr(db, "closed", False):
        return True
    return (type(exc).__module__.startswith("psycopg")
            and type(exc).__name__ in
            ("OperationalError", "InterfaceError"))


def _derive_connect(db, *, autocommit):
    """The re-stand factory a driver connection
    carries in itself: a fresh connect on the same
    DSN. A unit double carries none — its holder
    hands a factory in, or no re-stand stands."""
    from ..domainconn import is_driver_connection

    if not is_driver_connection(db):
        return None
    # The connection's stated DSN omits its password
    # (the driver's redaction); the password stands
    # on the connection's own info, and the factory
    # rejoins the two — the credential never leaves
    # the process that already holds the connection.
    dsn = db.info.dsn
    if db.info.password:
        from psycopg import conninfo

        dsn = conninfo.make_conninfo(dsn, password=db.info.password)

    def factory():
        import psycopg

        return psycopg.connect(dsn, autocommit=autocommit)

    return factory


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

    #: The stated cadence a failed re-stand backs
    #: off at (GR #2443): attempts stand at most
    #: this far apart, and a poll inside the backoff
    #: waits it out rather than failing at the
    #: caller's own cadence.
    RESTAND_BACKOFF_SECONDS = 60.0

    def __init__(self, db, channels, *, connect=None):
        db.autocommit = True
        self.db = db
        self.channels = tuple(channels)
        self._pending: list = []
        self._connect = (connect if connect is not None
                         else _derive_connect(db, autocommit=True))
        self._restand_failures = 0
        self._next_restand_at = 0.0
        #: Set by a re-stand that lands inside a poll:
        #: the consumer reads it as the wake it is —
        #: the standing state is re-read whole on the
        #: re-stood connection, as each cycle re-reads
        #: it — and names the fresh connection.
        self.restood = False

    def listen(self) -> None:
        """Stand the listener on its channels."""
        for channel in self.channels:
            self.db.execute(f"LISTEN {channel}")

    def poll(self, timeout: float = 0.0) -> list:
        """Collect the notices standing on the channels,
        waiting up to ``timeout`` seconds for the first:
        the readable ones join the pending set, the
        unreadable ones stand as dead letters, and both
        stand returned as they gathered.

        A gather that finds the connection lost
        re-stands it as the poll's own act (GR #2443)
        — a fresh connect and a fresh LISTEN, bounded
        by the stated backoff — and gathers on the
        re-stood connection: a wake cannot arrive on
        a dead LISTEN, so waiting for the next wake
        on one is a wait for an event the lost
        connection can no longer deliver."""
        try:
            return self._gather(timeout)
        except Exception as exc:
            if not _connection_lost(self.db, exc):
                raise
            self._restand(timeout)
            return self._gather(0.0)

    def _restand(self, timeout: float) -> None:
        """Re-stand the lost connection, bounded: a
        failed attempt backs off at the stated
        cadence and names itself; a poll inside the
        backoff waits out what the caller's timeout
        covers, then stands refused by name."""
        remaining = self._next_restand_at - time.monotonic()
        if remaining > 0:
            if timeout > 0:
                time.sleep(min(remaining, timeout))
            if time.monotonic() < self._next_restand_at:
                raise ConnectionRestandFailed(
                    "the listener's connection stands lost "
                    "and its re-stand stands backed off "
                    f"after {self._restand_failures} failed "
                    f"attempt(s); the next attempt stands "
                    f"at the stated cadence "
                    f"({self.RESTAND_BACKOFF_SECONDS:.0f}s)")
        if self._connect is None:
            raise ConnectionRestandFailed(
                "the listener's connection stands lost "
                "and no re-stand stands for it: the "
                "connection carries no factory and none "
                "was handed in")
        try:
            fresh = self._connect()
        except Exception as exc:
            self._restand_failures += 1
            self._next_restand_at = (time.monotonic()
                                     + self.RESTAND_BACKOFF_SECONDS)
            raise ConnectionRestandFailed(
                "the listener's connection stands lost "
                f"and its re-stand failed (attempt "
                f"{self._restand_failures}): {exc} — the "
                f"next attempt stands at the stated "
                f"cadence "
                f"({self.RESTAND_BACKOFF_SECONDS:.0f}s)") from exc
        try:
            self.db.close()
        except Exception:
            pass  # the corpse's close is not the act
        fresh.autocommit = True
        self.db = fresh
        self.listen()
        self._restand_failures = 0
        self._next_restand_at = 0.0
        self.restood = True

    def _gather(self, timeout: float) -> list:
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
    nothing: no read, no write, no record.

    A connection found lost is re-stood by the form
    itself (GR #2443): the listener's in its poll —
    a fresh connect and LISTEN, bounded by the
    listener's stated backoff, the re-stand standing
    as a wake whose cycle re-reads the standing state
    whole — and the acting connection in its cycle,
    the cycle run once more over the gathered ground.
    No consumer on this form waits for a unit restart
    to stand again."""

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

    def __init__(self, listener_db, db, *, connect=None):
        self.listener = NoticeListener(
            listener_db, self.CHANNELS, connect=connect)
        self.db = db
        self._acting_connect = _derive_connect(db, autocommit=False)
        self._restand_wake = False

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
        gathered = self.listener.poll(timeout=timeout)
        if self.listener.restood:
            # The re-stand's fresh connection carries
            # the consumer's name like the first
            # stand's did (GR #1692), and the re-stand
            # itself stands as a wake: the cycle it
            # opens re-reads the standing state whole
            # on the re-stood connection (GR #2443).
            self.listener.restood = False
            if self.CONNECTION_NAME:
                from ..domainconn import name_connection

                name_connection(self.listener.db,
                                self.CONNECTION_NAME)
            self._restand_wake = True
        return gathered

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
        wake, self._restand_wake = self._restand_wake, False
        if not self.listener.pending and not wake:
            return None
        items = self.listener.take_pending()
        notices = [n for n in items if isinstance(n, Notice)]
        dead = [n for n in items if isinstance(n, DeadLetter)]
        try:
            result = self._act(notices, dead)
        except Exception as exc:
            try:
                self.db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the original failure is the
                # record
            if not _connection_lost(self.db, exc):
                raise
            # The cycle found the acting connection
            # lost (GR #2443): re-stand it as the
            # cycle's own act and run the cycle once
            # more over the ground the wake gathered —
            # the boundary's rollback left nothing of
            # the failed attempt standing.
            self._restand_acting(exc)
            try:
                result = self._act(notices, dead)
            except Exception:
                try:
                    self.db.rollback()
                except Exception:
                    pass  # as the first attempt's close
                raise
        self.db.commit()
        return result

    def _restand_acting(self, exc) -> None:
        """Re-stand the acting connection: a fresh
        connect, named as the first stand's was
        (GR #1692), swapped in for the corpse. A
        re-stand that cannot stand names itself in
        the failure's place."""
        if self._acting_connect is None:
            raise ConnectionRestandFailed(
                "the acting connection stands lost and "
                "no re-stand stands for it: the "
                "connection carries no factory") from exc
        try:
            fresh = self._acting_connect()
        except Exception as restand_exc:
            raise ConnectionRestandFailed(
                "the acting connection stands lost and "
                f"its re-stand failed: {restand_exc}") from exc
        try:
            self.db.close()
        except Exception:
            pass  # the corpse's close is not the act
        self.db = fresh
        if self.CONNECTION_NAME:
            from ..domainconn import name_connection

            name_connection(self.db, self.CONNECTION_NAME)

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
