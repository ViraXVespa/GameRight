from __future__ import annotations
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .. import privacy, prverdict, statefold
from ..githubadapter import AdapterConfig
from ..tokens import TokenStore
from .journal_serve import make_handler


def _verification_pump(journal, stop: threading.Event) -> None:
    """Keep the chain frontier at the journal's head (GR #1346):
    the audit catches up here, in bounded chunks, never on a
    health answer's path. A full chunk means more may stand
    behind it — press on; a short one means the frontier stands
    at the head — rest until new rows land. A store that raises
    is rested on, not spun against: the health path's own probe
    is where its state is reported."""
    from ..journal import PUMP_ADVANCE_CHUNK

    while not stop.is_set():
        try:
            moved = journal.advance_verification(PUMP_ADVANCE_CHUNK)
        except Exception:
            moved = 0
            stop.wait(1.0)
            continue
        stop.wait(0.05 if moved >= PUMP_ADVANCE_CHUNK else 0.5)


def _initial_pump(journal, stop: threading.Event) -> None:
    """Keep the bounded initial record at the journal's
    head (GR #1354): refresh when the head has moved past
    the cached record, on a short cadence — the refresh is
    the whole record's one computation, done here, never
    on an initial read's path. A store that raises is
    rested on, not spun against."""
    while not stop.is_set():
        try:
            seq, _record, _at = journal.state_initial()
            top = journal.tail(1)
            head = top.events[0][0] if top.events else 0
            if head != seq:
                journal.refresh_initial(time.time())
        except Exception:
            stop.wait(1.0)
            continue
        stop.wait(1.0)


def _store_watch(journal, server: ThreadingHTTPServer, stop: threading.Event) -> None:
    """The serve's own watch over its store's connection
    (GR #1535): while the store's recovery stands inside its
    bound the serve serves on; the moment the store declares
    the connection lost for good, the watch stops the server,
    and ``serve`` ends the process on the same word — so the
    deployment's restart-on-failure supervision can do its
    one job, instead of a live process serving nothing. No
    second supervisor stands here: the watch is the serve
    reading its own store's state, beside the pumps that
    already read it."""
    while not stop.wait(1.0):
        if journal.connection_fatal():
            server.shutdown()
            return


def serve(journal_path: str, tokens_path: str, webhook_secret: str, host: str, port: int,
          config: AdapterConfig | None = None,
          view_scope: tuple[str, ...] | None = None,
          privacy_marks_path: str | None = None, checks_reader=None,
          holder_reader=None, store=None) -> None:
    """The journal serve: the old system's own process,
    whole. A deployment that has not cut over runs this —
    it opens its journal, stands its projection, runs its
    pumps and its watch, and serves the journal form. The
    domain serve is a separate composition
    (:func:`serve_domain`); no parameter of this function
    stands it up, and no branch in it reaches it."""
    # The journal opener is imported here, at its one call
    # site (GR #1837): the module also carries the domain
    # composition, and that process pays no journal import
    # for a call it never makes.
    from ..journal import open_journal

    journal = open_journal(journal_path)
    if store is None:
        # The typed store stands in the journal's own
        # database (GR #1565): the serve binds it by default,
        # so the deliveries routes and the boundary's tabling
        # stand wherever the re-derived serve runs.
        from ..typedstore import open_typed_store

        store = open_typed_store(journal_path)
        store.seed_components()
    tokens = TokenStore(tokens_path)
    # The privacy marks (GR #1471): a MarksFile over the
    # deployment's derived marks, re-read as the census
    # refresh rewrites it. No path, no censorship.
    marks = privacy.MarksFile(privacy_marks_path) \
        if privacy_marks_path else None
    server = ThreadingHTTPServer(
        (host, port),
        make_handler(journal, tokens, webhook_secret, config, view_scope,
                     privacy_marks=marks, checks_reader=checks_reader,
                     holder_reader=holder_reader, store=store))
    stop = threading.Event()
    pump = threading.Thread(
        target=_verification_pump, args=(journal, stop),
        daemon=True, name="signal-chain-verifier",
    )
    pump.start()
    if hasattr(journal, "refresh_initial"):
        initial_pump = threading.Thread(
            target=_initial_pump, args=(journal, stop),
            daemon=True, name="signal-initial-refresh",
        )
        initial_pump.start()
    if hasattr(journal, "connection_fatal"):
        watch = threading.Thread(
            target=_store_watch, args=(journal, server, stop),
            daemon=True, name="signal-store-watch",
        )
        watch.start()
    try:
        server.serve_forever()
    finally:
        stop.set()
        journal.close()
    if hasattr(journal, "connection_fatal") and journal.connection_fatal():
        # The store's word is final (GR #1535): the serve ends,
        # nonzero, so the supervision that already exists —
        # the deployment's restart-on-failure — fires. A serve
        # that stayed live on a lost journal is the hang this
        # issue files.
        raise SystemExit(
            "the journal's connection could not be re-established "
            "inside its bound; the serve ends so its supervision "
            "restarts it (GR #1535)")
