"""The local surface's egress (GR #2256).

The Author's main session is her contact. This
consumer LISTENs on the domain channel and the wake
channel. A PostgreSQL NOTIFY wakes it. It re-reads
the undelivered deliveries for her desk — the
repository owner — and the open exception wakes
whose consumer is that same desk. It hands a row to
the session only when the subject stands in this
surface's own purview: a worker or a card recorded
in its own surface observations. Another surface's
seats and boards stay with that surface. The session
dispatches a subagent for a row it accepts. A
delivery is marked delivered after the handoff
accepts it. A wake is not disposed here: the session
disposes it after it has taken the work, and this
process does not hand the same wake twice. A handoff
that raises leaves the row unmarked, and the cycle's
rollback drops any mark this cycle had already written.

The journal-era realization driver is not this path.
The notice is the wake. The row is the work.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..domainconsume.notices import DOMAIN, WakeReread
from ..domainwake.records import WAKE_CHANNEL


@dataclass
class DeskWork:
    """One row handed to the Author's main session.
    ``id`` is the deliveries row, or the wake row when
    ``table`` is ``wake_entries``. The session
    dispatches a subagent from ``kind``, ``summary``,
    and ``refs``."""

    id: int
    desk: str
    kind: str
    summary: str
    refs: dict
    table: str = "deliveries"


class EgressResult:
    """What one wake handed the session, and the dead
    letters the wake carried beside the notices."""

    def __init__(self, handed, dead):
        self.handed = list(handed)
        self.dead_letters = list(dead)


class GrokBuildEgress(WakeReread):
    """The Author's egress. ``desk`` is her identity,
    the repository owner the outbox and the exception
    wakes name. ``purview`` is this surface's own
    desk stamp on ``surface_observations``: a row is
    raised only when its worker or its card stands in
    those observations. ``deliver`` accepts one
    :class:`DeskWork`. With none given, a wake re-reads
    and hands nothing on: a row stays standing until a
    handoff accepts it."""

    CHANNELS = (DOMAIN, WAKE_CHANNEL)

    def __init__(self, listener_db, db, *, desk, purview,
                 deliver=None):
        super().__init__(listener_db, db)
        self.desk = desk
        self.purview = purview
        self.deliver = deliver
        self._handed_wakes: set[int] = set()
        self._scope: set[str] | None = None

    def _act(self, notices, dead):
        self._scope = None
        handed = []
        handed.extend(self._deliveries())
        handed.extend(self._exceptions())
        return EgressResult(handed, dead)

    def _scope_tokens(self) -> set[str]:
        if self._scope is None:
            rows = self._rows(
                "SELECT worker, issue_ref"
                " FROM surface_observations"
                " WHERE desk = %s",
                (self.purview,),
            )
            found: set[str] = set()
            for row in rows:
                worker = str(row.get("worker") or "")
                issue = str(row.get("issue_ref") or "")
                if worker:
                    found.add(worker)
                if issue:
                    found.add(issue)
            self._scope = found
        return self._scope

    def _in_purview(self, *tokens) -> bool:
        scope = self._scope_tokens()
        return any(
            token and str(token) in scope for token in tokens)

    def _deliveries(self):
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
            if not self._in_purview(
                    refs.get("issue_ref"), refs.get("pr_ref"),
                    refs.get("agent")):
                continue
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
        return handed

    def _exceptions(self):
        rows = self._rows(
            "SELECT id, kind, subject, refs, worker_name,"
            " issue_ref, pull_request_ref"
            " FROM standing_wake_entries"
            " WHERE consumer = %s AND disposition IS NULL"
            " ORDER BY id",
            (self.desk,),
        )
        handed = []
        for row in rows:
            wake_id = int(row["id"])
            if wake_id in self._handed_wakes:
                continue
            refs = row["refs"] if isinstance(row["refs"], dict) else {}
            if not self._in_purview(
                    row.get("worker_name"), row.get("subject"),
                    row.get("issue_ref"),
                    row.get("pull_request_ref"),
                    refs.get("issue_ref"), refs.get("pr_ref")):
                continue
            item = DeskWork(
                id=wake_id,
                desk=self.desk,
                kind=str(row["kind"]),
                summary=str(row["subject"] or ""),
                refs=dict(refs),
                table="wake_entries",
            )
            if self.deliver is None:
                continue
            self.deliver(item)
            self._handed_wakes.add(wake_id)
            handed.append(item)
        return handed
