"""The Grok Build desk's egress (GR #2256).

One main session is the desk, and it is the author's
contact. This consumer LISTENs on the domain channel.
A PostgreSQL NOTIFY wakes it. It re-reads the
undelivered deliveries for the desk and hands each to
that session, which dispatches a subagent worker. The
row is marked delivered after the handoff accepts it.
A handoff that raises leaves the row unmarked, and
the cycle's rollback drops any mark this cycle had
already written.

The journal-era realization driver is not this path.
The notice is the wake. The row is the work.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..domainconsume.notices import DOMAIN, WakeReread


@dataclass
class DeskWork:
    """One undelivered outbox row, handed to the desk's
    main session. ``id`` is the deliveries row. The
    session dispatches a subagent from ``kind``,
    ``summary``, and ``refs``."""

    id: int
    desk: str
    kind: str
    summary: str
    refs: dict


class EgressResult:
    """What one wake handed the session, and the dead
    letters the wake carried beside the notices."""

    def __init__(self, handed, dead):
        self.handed = list(handed)
        self.dead_letters = list(dead)


class GrokBuildEgress(WakeReread):
    """The desk's egress consumer. ``desk`` is the
    outbox name it re-reads. ``deliver`` accepts one
    :class:`DeskWork`. With none given, a wake re-reads
    and hands nothing on: a row stays undelivered until
    a handoff accepts it."""

    CHANNELS = (DOMAIN,)

    def __init__(self, listener_db, db, *, desk="Grok Build",
                 deliver=None):
        super().__init__(listener_db, db)
        self.desk = desk
        self.deliver = deliver

    def _act(self, notices, dead):
        rows = self._rows(
            "SELECT id, desk, kind, summary, refs"
            " FROM deliveries"
            " WHERE desk = %s AND delivered_at IS NULL"
            " ORDER BY id",
            (self.desk,),
        )
        handed = []
        for row in rows:
            refs = row["refs"] if isinstance(row["refs"], dict) else {}
            item = DeskWork(
                id=int(row["id"]),
                desk=str(row["desk"]),
                kind=str(row["kind"]),
                summary=str(row["summary"] or ""),
                refs=dict(refs),
            )
            if self.deliver is None:
                continue
            self.deliver(item)
            self.db.execute(
                "UPDATE deliveries SET delivered_at = clock_timestamp()"
                " WHERE id = %s AND delivered_at IS NULL",
                (item.id,),
            )
            handed.append(item)
        return EgressResult(handed, dead)
