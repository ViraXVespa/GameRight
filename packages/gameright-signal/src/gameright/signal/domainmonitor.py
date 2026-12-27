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

``build_monitor`` stands the Monitor up over the
Muse surface's standing store for a deployment
runner: the agents folder the current runtime writes
(``agentfeed``, GR #2009), the sink writing the
deployment's domain database, and the runner's wake
the deployment's own. The transcript derivation
(``surfacemonitor`` over the Muse driver's session
files) stands for the stores that carry transcripts,
Grok Build's among them, and builds its Monitor
through the same sink when its turn comes.
"""

from __future__ import annotations

__all__ = ["DomainSurfaceSink", "build_monitor"]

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


class DomainSurfaceSink:
    """The Monitor's sink over one domain connection:
    ``append(event)`` lands the event's row, committed,
    or stands silent where the movement already stands
    (its source key taken). An event whose type is not
    one of the Monitor's four movements is refused
    loudly — a sink that drops what it does not know
    would lose signal without a trace."""

    def __init__(self, db):
        self.db = db

    def append(self, event) -> bool:
        """Land one derived movement. Returns True where
        the row stands new, False where its source key
        already stood (the movement landed before)."""
        kind = _KIND_BY_TYPE.get(str(event.type))
        if kind is None:
            raise ValueError(
                f"no surface-observation kind carries the "
                f"event type {event.type!r}: the Monitor's "
                f"movements are started, finished, activity, "
                f"screen")
        refs = event.refs or {}
        try:
            cursor = self.db.execute(
                _INSERT_SQL,
                (
                    str(event.worker or ""),
                    kind,
                    str(event.summary or ""),
                    str(getattr(event, "label", "") or ""),
                    str(event.sub_contact or ""),
                    str(refs.get("issue_ref") or ""),
                    float(event.occurred_at),
                    str(event.source_key),
                ),
            )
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
