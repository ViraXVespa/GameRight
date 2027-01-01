"""The Surface Monitor's domain sink (GR #1957): the
Monitor's derived movements landing in the domain
layer — the second link of the Monitor build, the
first being the schema's surface_observations table
and the third the composed member the page reads.

The Monitor (``surfacemonitor``, GR #1724) derives a
worker's lifecycle and current act from the surface's
own session records and hands each movement to a sink
with the journal's shape — ``append(event)``. Its
journal sink retired with the journal. This sink is
the domain form: each event lands as one
``surface_observations`` row, in its own transaction,
keyed by the event's own source key, so a movement
derived twice — two polls, or the Monitor and the
runtime adapter's observed path deriving the same
movement, whose keys the Monitor states are identical
by construction — lands once. The write fires the
read layer's presentation notice by the table's own
trigger, as every domain write does: the composed
state's surface-observation member refreshes off the
row, and no second channel stands.

The translation is the event's own fields, carried
whole: the worker key the Monitor joined, the kind
(the event type's own suffix), the readable summary,
the started event's work label, the desk the lineage
names, the issue reference the spawn stated, and the
movement's own moment. Nothing is re-derived here —
what a record means is the Monitor's; this module
only lands it.

The landing also writes the worker's liveness onto
its row, in the same transaction (GR #2239): a row
under the movement's worker name stands up where
none stands — existence from observation, the form
GR #2177's joined view stated as a branch and this
write states as a row — and an open row under that
name takes the stamp, alive where the movement is
no finish and not alive where it is one, last-seen
the movement's own moment, never moved backwards.
The stamp lands only where the movement itself
stands new: a replayed movement (its source key
taken) re-stamps nothing, so the row states the
newest observation the layer has landed, in the
order it landed. A row the reported path wrote
under another name for the same seat keeps no
stamp; the stamp keys on the observation's own
name, and joining the two names is a spawn-record
fact outside this sink.

The landing also parents the row (GR #2825): where
the row's parent stands null and the movement's
stated desk — the lineage's desk, in the Monitor's
derivation — names a standing desk row in the
standing vocabulary's form, the row takes that desk
root as its parent, in the same transaction: the
reported path's desk join (GR #1817) carried to the
Monitor's landing point, so a runtime-derived row
joins its desk at its first landed movement. The
sink carries the lineage's standing reconcile
beside the landing (``reconcile_worker_desks``):
the pairs the Monitor resolves from the runtime
leg's verified population, applied to every
standing row under an agent's name whose parent
stands null — the feed that reaches rows no
movement of their own will land again.

The sink is also the private sphere's check for both
of the Monitor's legs (GR #2793): a movement whose
worker name — the agent id the filesystem leg derives
over and the runtime leg joins on — stands under a
private mark in the layer (``privatemarks``) lands
nothing here: no observation row, no worker row stood
up, no liveness stamp. Both legs land through this
one sink, so the check at this point is each leg's
own: the filesystem leg's activity and the runtime
leg's terminal closure are refused by the same read,
each proved at its own path. The check reads the
marks on the sink's own connection, in the landing's
transaction, and stands on driver connections only —
a unit double has no layer behind it, as the
connection naming below states for its own act.

The sink also carries the cycle's enrolment pass
(GR #2883): the enrolment derivation
(``domainenrolment``, GR #2851) named this cycle as
its standing caller from its first landing, and the
call stands here — each cycle the runners run closes
with the pass over the sink's connection: the
registry baseline (each surface's standing enrolment
or revocation moment carried in where no derived row
stands for it yet) and the store leg for each store
standing on the cycle's host. The pass is the sink's
second landing, beside the movements': it derives
from the layer's own registry rows and the host's
store files, never from the feed, and its rows stand
keyed by their source keys, so the cycle's repetition
lands nothing twice — a hand-run of the derivation
and the cycle's own pass are one record, never two.

``build_monitor`` stands the Monitor up over the
Muse surface's standing store for a deployment
runner: the agents folder the current runtime writes
(``agentfeed``, GR #2009), the sink writing the
deployment's domain database, and the runner's wake
the deployment's own. ``build_grok_monitor`` stands
the same sink over a Grok session store (GR #2256,
GR #2327). That store is one surface's own: every
lineage in it stands under the surface's registered
desk — session ids there are minted per session, so
no declaration can name a lineage root in advance —
and its root sessions are the surface's work units
under the converted feed (the desk contact and the
queue's headless sessions alike), deriving their own
standing as the surface's rows above the workers
they spawn. The runner form that stands it in a
deployment is ``grokmonitor``'s.
"""

from __future__ import annotations

from .statevocabulary import desk_name

__all__ = ["DomainSurfaceSink", "build_monitor", "build_grok_monitor"]

_KIND_BY_TYPE = {
    "worker.started": "started",
    "worker.finished": "finished",
    "worker.activity": "activity",
    "worker.screen": "screen",
}

_INSERT_SQL = """
INSERT INTO surface_observations
    (worker, kind, summary, label, desk, issue_ref,
     occurred_at, source_key)
VALUES (%s, %s, %s, %s, %s, %s,
        to_timestamp(%s), %s)
ON CONFLICT (source_key) DO NOTHING
"""

_ENSURE_WORKER_SQL = """
INSERT INTO workers (name, kind, standing)
SELECT %s, '', 'open'
WHERE NOT EXISTS (
    SELECT 1 FROM workers WHERE name = %s)
"""

_STAMP_SQL = """
UPDATE workers
SET alive = %s,
    last_seen = GREATEST(last_seen, to_timestamp(%s))
WHERE name = %s AND standing = 'open'
  AND (last_seen IS NULL
       OR to_timestamp(%s) >= last_seen)
"""

#: The desk join at the Monitor's landing point (GR
#: #2825, the reported path's form at GR #1817): the
#: row under the movement's worker name, its parent
#: standing null, takes the desk row the stated
#: desk names. The join names a desk row only —
#: the Monitor states a desk, never a worker parent —
#: and a desk naming no such row parents nothing.
#: The desk test is the derived enrolled set (GR
#: #3074): a root the enrolment derivation does not
#: enrol parents nothing here, as it resolves
#: nothing in the read layer — the parenting
#: derivations match against the derived set, in
#: the verdict's form.
_PARENT_SQL = """
UPDATE workers w
SET parent_id = d.id
FROM workers d
WHERE w.name = %s AND w.parent_id IS NULL
  AND w.id <> d.id
  AND d.name = %s
  AND d.parent_id IS NULL
  AND EXISTS (SELECT 1 FROM standing_enrolled_desks e
              WHERE e.desk_name = d.name)
"""


class DomainSurfaceSink:
    """The Monitor's sink over one domain connection:
    ``append(event)`` lands the event's row, committed,
    or stands silent where the movement already stands
    (its source key taken). A movement that stands new
    also stamps its worker's row in the same
    transaction — the row stood up where none stands,
    its liveness written at the observation. An event
    whose type is not one of the Monitor's four
    movements is refused loudly — a sink that drops
    what it does not know would lose signal without
    a trace."""

    def __init__(self, db):
        self._db = None
        self.db = db

    def _marked(self, worker: str) -> bool:
        """The private sphere's check at this leg's
        landing point (GR #2793): whether a private mark
        stands on the movement's worker name — the agent
        id both of the Monitor's legs key on — read on
        the connection this sink already holds, ahead of
        the landing, in the landing's own transaction.
        The check stands on driver connections only, in
        the naming's form below: a unit double has no
        layer standing behind it, so no mark can stand
        against it and nothing can land in one."""
        from .domainconn import is_driver_connection
        from .privatemarks import is_marked

        if not is_driver_connection(self._db):
            return False
        return is_marked(self._db, worker)

    @property
    def db(self):
        return self._db

    @db.setter
    def db(self, connection) -> None:
        # The Monitor's standing connection carries
        # its name (GR #1692, domainconn's form):
        # the sink is handed its connection at its
        # stand and again at every re-make, and the
        # naming rides the assignment, so a re-made
        # connection stands named from its first
        # act. A connection already carrying a name
        # keeps it — the serve hands the sink its
        # own write connection for a publication's
        # act, and that connection's name is the
        # serve's. The naming stands on driver
        # connections only: a unit double has no
        # backend to name.
        from .domainconn import (
            connection_name, is_driver_connection,
            name_connection)

        self._db = connection
        if (connection is not None
                and is_driver_connection(connection)
                and connection_name(connection) == ""):
            name_connection(connection, "monitor")

    def append(self, event) -> bool:
        """Land one derived movement. Returns True where
        the row stands new, False where its source key
        already stood (the movement landed before), and
        False where a private mark stands on the worker
        (GR #2793: the movement does not stand at all —
        no observation row, no worker row stood up, no
        liveness stamp)."""
        kind = _KIND_BY_TYPE.get(str(event.type))
        if kind is None:
            raise ValueError(
                f"no surface-observation kind carries the "
                f"event type {event.type!r}: the Monitor's "
                f"movements are started, finished, activity, "
                f"screen")
        refs = event.refs or {}
        worker = str(event.worker or "")
        if worker and self._marked(worker):
            return False
        occurred = float(event.occurred_at)
        try:
            cursor = self.db.execute(
                _INSERT_SQL,
                (
                    worker,
                    kind,
                    str(event.summary or ""),
                    str(getattr(event, "label", "") or ""),
                    str(event.sub_contact or ""),
                    str(refs.get("issue_ref") or ""),
                    occurred,
                    str(event.source_key),
                ),
            )
            if cursor.rowcount > 0:
                self.db.execute(
                    _ENSURE_WORKER_SQL, (worker, worker))
                self.db.execute(
                    _STAMP_SQL,
                    (kind != "finished", occurred,
                     worker, occurred),
                )
                desk = desk_name(
                    str(event.sub_contact or ""))
                if desk and desk != worker:
                    # The parenting stands on driver
                    # connections only, in the private
                    # check's form: a unit double has no
                    # layer behind it, so nothing parents
                    # in one.
                    from .domainconn import (
                        is_driver_connection)
                    if is_driver_connection(self._db):
                        self.db.execute(
                            _PARENT_SQL, (worker, desk))
            self.db.commit()
        except Exception:
            try:
                self.db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the original failure is the
                # record
            raise
        return cursor.rowcount > 0

    def reconcile_worker_desks(self, pairs) -> int:
        """The lineage's standing reconcile (GR #2825):
        parent every standing row under an agent's name
        whose parent stands null under the desk row
        its resolved desk names — the pairs the
        enrolment cycle resolves from the layer's own
        observation-stated desks (agent id to declared
        desk name), in one transaction. Returns the rows parented.
        The act stands on driver connections only, in
        the private check's form: a unit double has no
        layer behind it, so nothing parents in one. A
        pair whose desk names no standing desk row
        parents nothing — the read layer pictures the
        row under the conditions kind, in its own form."""
        from .domainconn import is_driver_connection

        if not is_driver_connection(self._db):
            return 0
        parented = 0
        try:
            for agent, desk in pairs.items():
                desk = desk_name(str(desk or ""))
                if not desk or desk == agent:
                    continue
                cursor = self.db.execute(
                    _PARENT_SQL, (agent, desk))
                parented += cursor.rowcount or 0
            self.db.commit()
        except Exception:
            try:
                self.db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the original failure is the
                # record
            raise
        return parented

    def derive_enrolments(self, now, *, stores=None) -> list[str]:
        """The cycle's enrolment pass over this sink's
        connection (GR #2883): the enrolment derivation
        (``domainenrolment``'s ``derive_cycle``) run as
        one leg of the Monitor's cycle — the registry
        baseline, then the store leg for each store
        standing on this host, ``stores`` the (surface
        key, configuration path) pairs where the caller
        names them and the host's own standing stores
        where it does not. The pass stands on driver
        connections only, in the private check's form:
        a unit double has no layer behind it, so no
        enrolment can stand against it and the pass
        derives nothing there. Returns the writes
        performed."""
        from .domainconn import is_driver_connection
        from .domainenrolment import derive_cycle

        if not is_driver_connection(self._db):
            return []
        if stores is None:
            stores = _standing_stores()
        return derive_cycle(self._db, stores, now=now)


def _standing_stores() -> list:
    """The surface stores standing on this host, as
    (surface key, configuration path) pairs: the
    surface store's directory, each configuration
    standing in it naming its surface by its stem —
    the enumeration the store's own locate act reads
    (``surfacecredential``)."""
    from gameright.core import surfacecredential as cred

    directory = cred.config_dir()
    if not directory.is_dir():
        return []
    return [(path.stem, path)
            for path in sorted(directory.glob("*.json"))]


def build_monitor(db, root, *, sub_contacts=None):
    """The Surface Monitor standing over the Muse
    surface's standing store at ``root`` — the agents
    folder the current runtime writes — its movements
    landing through the domain sink on ``db``: the form
    a deployment runner stands (``agentfeed``'s runner
    carries its wake). ``sub_contacts`` maps an agent id
    to its desk's name, where the deployment declares
    one."""
    from .agentfeed import AgentFeedMonitor, AgentFeedReader

    return AgentFeedMonitor(
        AgentFeedReader(root),
        sub_contacts=sub_contacts,
        sink=DomainSurfaceSink(db),
    )


def build_grok_monitor(db, root, *, sub_contacts=None, cursor=None):
    """The Surface Monitor over a Grok session store
    at ``root``, its movements landing through the
    domain sink on ``db``.

    The store is one surface's own, so the Monitor
    carries the surface's registered desk (the desk on
    its row in the layer's ``surfaces`` table) for every
    lineage in it;
    ``sub_contacts`` maps a lineage root to a desk's
    name where a deployment declares one for a named
    root, and still overrides. The store's root
    sessions derive their own standing (``root_workers``):
    under the converted feed they are the surface's
    work units — the desk contact and the queue's
    headless sessions — and a session a spawn joins
    derives as its worker, exactly as it stood.
    ``cursor`` hands back a persisted frontier where a
    deployment's runner kept one."""
    from .grokdriver import SURFACE, GrokCliDriver
    from .surfacemonitor import SurfaceMonitor

    sink = DomainSurfaceSink(db)
    row = db.execute(
        "SELECT desk FROM surfaces WHERE key = %s", (SURFACE,)).fetchone()
    db.commit()
    if row is None:
        raise ValueError(f"the layer holds no surfaces row for {SURFACE}")
    return SurfaceMonitor(
        GrokCliDriver(root),
        sub_contacts=sub_contacts,
        desk=row[0],
        root_workers=True,
        cursor=cursor,
        sink=sink,
    )
