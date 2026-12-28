from __future__ import annotations
import threading
from .domain_serve_writes import DomainServeWrites
from .domain_serve_reads import DomainServeReads
from .domain_serve_health import DomainServeHealth


class DomainServe(DomainServeWrites, DomainServeReads, DomainServeHealth):
    """The serve's standing on the settled domain layer
    (GR #1769 — the cutover build of the GR #1763 series).

    Where a deployment declares the domain layer (its
    ``domain_init`` declaration, initialized by the setup
    act — the operator's populate command at stand-up or
    since; the serve's startup initializes nothing,
    GR #1834), this class carries the domain serve's
    standing (see
    :func:`serve_domain`): the GitHub webhook intake writes
    through ``domainwrite``'s webhook writer (a push
    delivery's design documents enriched by the intake's
    own read before the write, GR #1883), the token
    publications route to the domain writers by type,
    ``/state`` answers ``domainread``'s prepared document,
    ``/pr-verdict`` composes from the read layer, and the
    claims and deliveries reads compose from the domain
    tables. No journal stands in this composition — the
    domain serve's process opens none (GR #1813), and none
    stands anywhere: the journal serve, the old system's
    own process, is retired (GR #2024).

    The routing's dispositions, stated once here: a worker
    lifecycle publication lands through ``worker_event``
    (a ``worker.heartbeat_missed`` publication takes the
    router's standing turn and lands as the worker's
    death); the queues' job movements land
    through ``resource_transition`` on their own queue
    (the gpu queue, and the heavy-cpu queue since
    GR #2047); a
    ``trigger.fired`` publication lands through
    ``trigger_firing`` — the trigfire adoption (GR #1728's
    remainder, completed here). A publication whose type
    has no home in the domain layer is answered with the
    type named under ``unmapped`` and writes nothing: the
    channel-state derivations of the old fold
    (``gpu.tenant_*``, ``gpu.chain_stalled``) are derived
    from the resource rows by the read layer instead, and
    the journal-only data (``worker.screen``,
    ``worker.activity``) stand named as the cut's remainder
    on GR #1769's face rather than landing in a store that
    holds no row for them. Nothing is silently dropped:
    the answer names every type it did not land.

    Writes serialize on one connection under a lock — the
    domain writers are transactional and short, and the
    serve's correctness never rested on write parallelism.
    Reads take their own short-lived connections. The
    presentation refresher stands on its own connection,
    in the read layer's own form.
    """

    def __init__(self, dsn: str):
        import psycopg

        from ..domainwrite import DomainWriter

        self._psycopg = psycopg
        self._dsn = dsn
        self._write_lock = threading.Lock()
        # The serve's connections carry their names
        # from their birth (GR #1692): the standing
        # write connection as serve-write, each
        # per-act read connection as serve-read —
        # the read layer's bound branch reads the
        # names off the server's own activity.
        self._write_db = psycopg.connect(
            dsn, application_name="serve-write")
        self._writer = DomainWriter(self._write_db)
        self._refresher_thread: threading.Thread | None = None

    def _connect(self):
        return self._psycopg.connect(
            self._dsn, application_name="serve-read")

    # -- writes ------------------------------------------------------


    #: The push trigger's document read seam (GR #1883):
    #: the shipped fetcher rides the house's standing
    #: ``gh`` access; a test's serve carries its own.
    document_fetcher = None


    # -- reads -------------------------------------------------------


    # -- the refresher -------------------------------------------------
