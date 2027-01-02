from __future__ import annotations
import threading
from .domain_serve_writes import DomainServeWrites
from .domain_serve_reads import DomainServeReads
from .domain_serve_health import DomainServeHealth
from .domain_serve_sampler import DomainServeSampler
from .domain_serve_owner import DomainServeOwner
from .domain_serve_enrolments import DomainServeEnrolments
from .domain_serve_landing import DomainServeLanding
from .domain_serve_revival import DomainServeRevival
from .domain_serve_ownernotes import DomainServeOwnerNotes
from .domain_serve_conditionroute import DomainServeConditionRoute
from .domain_serve_detection import DomainServeDetection
from .domain_serve_divergence import DomainServeDivergence
from .domain_serve_wiring import DomainServeWiring


#: The read bound's statement (GR #1642), set on a
#: bounded connection at its opening: thirty seconds,
#: the weighed value stated at ``DomainServe._connect``.
_READ_BOUND = "SET statement_timeout = '30s'"


class DomainServe(DomainServeWrites, DomainServeReads, DomainServeHealth,
                  DomainServeSampler, DomainServeOwner,
                  DomainServeEnrolments, DomainServeLanding,
                  DomainServeRevival, DomainServeOwnerNotes,
                  DomainServeConditionRoute, DomainServeDetection,
                  DomainServeWiring, DomainServeDivergence):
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
    own read before the write, GR #1883), the surface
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
    Reads take their own short-lived connections, each
    carrying the read bound (GR #1642: a statement past
    the bound is cancelled by the store and refused
    named, never a hung door). The wake listener stands
    on its own connection, in the read layer's own form.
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
        # The page's wake hub (GR #2687): the wake
        # listener publishes the standing generation
        # here as the layer moves, and the /wake route's
        # subscribers take the wake from it — the serve
        # holds the page's push channel in its own
        # process.
        from .wake_hub import WakeHub

        self.wake_hub = WakeHub()
        self._refresher_thread: threading.Thread | None = None
        self._sampler_thread: threading.Thread | None = None
        self._enrolment_thread: threading.Thread | None = None
        self._landing_thread: threading.Thread | None = None
        self._revival_thread: threading.Thread | None = None
        self._ownernotes_thread: threading.Thread | None = None
        self._condition_route_thread: threading.Thread | None = None
        self._detection_thread: threading.Thread | None = None
        self._wiring_thread: threading.Thread | None = None
        self._divergence_thread: threading.Thread | None = None
        # The estate's directory (GR #3040, leg 7): the
        # deployment directory this serve stands in,
        # named by serve_domain at the serve's start —
        # the landing cycle's configuration reads it.
        # A serve constructed without one carries none,
        # and the cycle's configuration stands in its
        # unconfigured form.
        self._estate_dir = None

    def _connect(self, *, bound: bool = True):
        """One short-lived connection off the serve's
        DSN — the seam every read the serve answers
        takes (the reads, the health probe, the sample
        and acknowledgement acts riding them).

        The read bound (GR #1642, the door-silence
        cure): a bounded connection carries
        ``statement_timeout`` set at its opening, in
        the house's standing form (the read layer's
        apply sets its ``lock_timeout`` the same way).
        A statement that runs past the bound — a
        pathological view, a composition stuck at a
        busy head — is cancelled by the store, and the
        cancellation surfaces through the routes'
        standing named refusal (GR #2142): the reader
        is answered inside the bound, and no reader's
        connection is held without limit while the
        door's other paths answer on. The bound is
        weighed at thirty seconds: the prepared read
        measures milliseconds at standing scale and
        the verdict composition seconds at most, so a
        statement past the bound is a defect to name,
        not a wait to extend.

        The wake listener's ear is the one unbounded
        caller (``bound=False``): its wait is a driver
        wait, not a statement.

        Every connection this seam makes carries the
        serve-read name from its birth (GR #1692):
        the read layer's bound branch reads the
        name off the server's own activity, the
        listener's stand renaming its own to
        serve-refresh."""
        db = self._psycopg.connect(
            self._dsn, application_name="serve-read")
        if bound:
            db.execute(_READ_BOUND)
        return db

    # -- writes ------------------------------------------------------


    #: The push trigger's document read seam (GR #1883):
    #: the shipped fetcher rides the house's standing
    #: ``gh`` access; a test's serve carries its own.
    document_fetcher = None


    # -- reads -------------------------------------------------------


    # -- the wake listener ---------------------------------------------
