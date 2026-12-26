from __future__ import annotations
import threading
from ..journal import (
    GENESIS,
    HEALTH_ADVANCE_BUDGET,
    AppendResult,
    ChainFrontier,
    HealthResult,
    ReadResult,
    VerifyResult,
    _chain,
)
from .. import journal_postgres as _journal_postgres
from .schema import PostgresSchema
from .connection import PostgresConnection
from .append import PostgresAppend
from .reads import PostgresReads
from .standing import PostgresStanding
from .state import PostgresState
from .subscribe import PostgresSubscribe


class PostgresJournal(PostgresSchema, PostgresConnection, PostgresAppend, PostgresReads, PostgresStanding, PostgresState, PostgresSubscribe):
    """The optional server store: the journal contract over
    Postgres, with NOTIFY/LISTEN push on append."""

    def __init__(self, dsn: str):
        psycopg = _journal_postgres._driver()
        self._dsn = dsn
        self._unique_violation = psycopg.errors.UniqueViolation
        # The lost-connection error class (GR #1535): the
        # driver's word for a connection that no longer answers
        # — closed by the server, refused, or used after close.
        self._conn_errors = (psycopg.OperationalError, psycopg.InterfaceError)
        self._lock = threading.Lock()
        # The connection supervision's state (GR #1535): the
        # standing outage's first moment and the fatal latch,
        # under their own lock — the health path reads them
        # without waiting on the journal lock a recovery in
        # flight is holding. The last answered count rides
        # along, for the recovering health answer to state as
        # what it is: the last the store answered, not the
        # present.
        self._conn_lock = threading.Lock()
        self._outage_since: float | None = None
        self._fatal = False
        self._last_count: int | None = None
        self._db = psycopg.connect(dsn)
        try:
            self._apply_schema()
        except Exception:
            self._db.close()
            raise
        self._frontier = ChainFrontier()

    # -- the open's schema (GR #1685) -----------------------
    # The open stands the schema in two classes. The ensures
    # — the tables, the standing rows' form, the state view's
    # statements — are idempotent re-statements that take no
    # lock on the events table past a reader's, and they run
    # at every open, as they always have. The migrations —
    # the dedupe index, the events indexes, the census
    # trigger's statement — take locks on events an open
    # reader transaction blocks, the trigger's the table's
    # exclusive lock; they run only while the database's own
    # form record stands behind this build's, and the open
    # that runs them writes the record. Before this split an
    # open re-stated the migrations whole, and a restart
    # while any journal reader stood in an open transaction
    # — the journal's own main connection rests in one after
    # any read — hung inside the trigger's DROP without
    # bound, the lock queue stalling the chain's ordinary
    # reads and appends behind it. The open's whole section
    # runs under a stated lock bound, retried whole a stated
    # number of times; a window that cannot stand inside the
    # bound refuses with JournalOpenLockTimeout, never a hang.


    # -- the connection supervision (GR #1535) -------------
    # The main connection's life, supervised by the store
    # itself: an operation that meets a lost connection hands
    # it to the recovery below, and the health answer and the
    # serve read the standing state without the journal lock.


    # -- the state reads (GR #1260's door, GR #1656's form) --
    # The standing state the page consumes is composed at the
    # journal from the standing rows, by the reads below: the
    # record whole at the journal's head, so the endpoint's
    # first call stands the page complete. The SQL-view form
    # this door first carried — the signal_state view
    # (stateview/) returning the state in one query —
    # stands retired (GR #1656, completed by GR #1682). The
    # schema is versioned with the package and applied whole
    # at every open.
    #
    # The state reads run on their own connections, never
    # the journal's (GR #1300): a state computation at the
    # live journal's scale runs for seconds, and on the
    # shared connection under the journal lock it held every
    # other path — /health, /feed, appends — silent behind
    # it. A fresh connection per read stages its own staged
    # derivations (the stage is session state) and answers
    # independently; the lock keeps only the append path
    # and the plain reads, whose statements are short.


    def close(self) -> None:
        with self._lock:
            self._db.close()
