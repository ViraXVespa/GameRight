from __future__ import annotations

"""**The Resource Monitor's writers** land the resource
queue system's own carriage (GR #1726 — the lifecycle
facts ``resourcequeue`` journals today) as rows in
``resource_queue``, and the worktree pool's movements
(GR #1731) as rows in ``worktree_queue``:

- A queue transition matches its row by the carriage's
  natural key — queue, class, submitter, and the
  submit's own stamp for the queued act; the standing
  non-terminal row for the acts that follow it. A
  ``started`` with no standing row writes nothing and
  says so: the carriage's earlier half stands outside
  this act, and no queued moment is fabricated for it.
  A refusal is its own row, carrying its reason, as the
  receipts rule states failures.
- A pool movement names its tree by path: ``prepared``
  enters the entry (an entry stands only once its
  preparation is done — the queue doctrine as table
  shape), ``assigned`` takes it (and links the Job that
  took it where the worker's open Job stands),
  ``released`` and ``quarantined`` retire it to
  ``spent`` — the schema's three states are the design's,
  and the two retirements are distinguished in the
  pool's own record, not in the queue's states.
"""
from datetime import datetime, timezone
from .payload import RESOURCE_QUEUES, _stamp
from .upsert import ensure_repository, ensure_worker
from .documents import issue_id_for


class ResourceWrites:
    def resource_transition(self, queue: str, record: dict, kind: str,
                            *, reason: str = "") -> list[str]:
        """One resource queue lifecycle transition (the
        queue system's own carriage facts, GR #1726),
        written as its ``resource_queue`` row. ``kind``
        is the carriage's word: queued, started, finished,
        failed, refused. Returns the writes performed."""
        if queue not in RESOURCE_QUEUES:
            raise ValueError(
                f"unknown resource queue {queue!r} — the schema stands "
                f"the design's two: {', '.join(RESOURCE_QUEUES)}")
        handler = {
            "queued": self._resource_queued,
            "started": self._resource_started,
            "finished": self._resource_finished,
            "failed": self._resource_failed,
            "refused": self._resource_refused,
        }.get(kind)
        if handler is None:
            raise ValueError(
                f"unknown transition {kind!r} — the carriage's words "
                "are queued, started, finished, failed, refused")
        return self._transact(lambda: handler(queue, record, reason))

    def _resource_worker_issue(self, record) -> tuple[int | None, int | None]:
        worker_id = None
        if record.get("submitted_by"):
            worker_id = ensure_worker(self.db, str(record["submitted_by"]))
        issue_id = None
        ref = str(record.get("issue") or "")
        if "#" in ref:
            head, _, tail = ref.rpartition("#")
            if head and tail.isdigit():
                repo_id = ensure_repository(self.db, head)
                issue_id = issue_id_for(self.db, repo_id, int(tail))
        return worker_id, issue_id

    def _resource_key(self, queue, record) -> tuple:
        return (queue, str(record.get("class", "")),
                str(record.get("submitted_by", "")))

    def _resource_queued(self, queue, record, reason) -> list[str]:
        worker_id, issue_id = self._resource_worker_issue(record)
        queued_at = _stamp(record.get("submitted_at")) \
            or datetime.now(timezone.utc)
        _, kind, _ = self._resource_key(queue, record)
        standing = self.db.execute(
            "SELECT id FROM resource_queue WHERE queue = %s AND kind = %s"
            " AND worker_id IS NOT DISTINCT FROM %s AND queued_at = %s",
            (queue, kind, worker_id, queued_at),
        ).fetchone()
        if standing is not None:
            return []
        row_id = int(self.db.execute(
            "INSERT INTO resource_queue"
            " (queue, kind, state, worker_id, issue_id, queued_at)"
            " VALUES (%s, %s, 'queued', %s, %s, %s) RETURNING id",
            (queue, kind, worker_id, issue_id, queued_at),
        ).fetchone()[0])
        self._note("resource_queue", row_id, f"{queue}:{kind}")
        return ["resource.queued"]

    def _resource_standing(self, queue, record) -> int | None:
        """The standing non-terminal row a following
        transition acts on, by the carriage's natural key
        (queue, class, submitter), latest first."""
        _, kind, by = self._resource_key(queue, record)
        worker_id = ensure_worker(self.db, by) if by else None
        row = self.db.execute(
            "SELECT id FROM resource_queue WHERE queue = %s AND kind = %s"
            " AND worker_id IS NOT DISTINCT FROM %s"
            " AND state IN ('queued', 'started')"
            " ORDER BY queued_at DESC LIMIT 1",
            (queue, kind, worker_id),
        ).fetchone()
        return int(row[0]) if row is not None else None

    def _resource_started(self, queue, record, reason) -> list[str]:
        row_id = self._resource_standing(queue, record)
        if row_id is None:
            return ["resource.no_standing_row"]
        self.db.execute(
            "UPDATE resource_queue SET state = 'started', started_at = %s"
            " WHERE id = %s",
            (_stamp(record.get("started_at")) or datetime.now(timezone.utc),
             row_id),
        )
        _, kind, _ = self._resource_key(queue, record)
        self._note("resource_queue", row_id, f"{queue}:{kind}")
        return ["resource.started"]

    def _resource_finished(self, queue, record, reason) -> list[str]:
        row_id = self._resource_standing(queue, record)
        if row_id is None:
            return ["resource.no_standing_row"]
        finished = _stamp(record.get("finished_at_epoch")) \
            or _stamp(record.get("finished_at")) \
            or datetime.now(timezone.utc)
        self.db.execute(
            "UPDATE resource_queue SET state = 'finished', finished_at = %s"
            " WHERE id = %s",
            (finished, row_id),
        )
        _, kind, _ = self._resource_key(queue, record)
        self._note("resource_queue", row_id, f"{queue}:{kind}")
        return ["resource.finished"]

    def _resource_failed(self, queue, record, reason) -> list[str]:
        row_id = self._resource_standing(queue, record)
        if row_id is None:
            return ["resource.no_standing_row"]
        finished = _stamp(record.get("finished_at_epoch")) \
            or _stamp(record.get("finished_at")) \
            or datetime.now(timezone.utc)
        self.db.execute(
            "UPDATE resource_queue SET state = 'failed', finished_at = %s,"
            " error = %s WHERE id = %s",
            (finished, reason or str(record.get("reason") or "failed"),
             row_id),
        )
        _, kind, _ = self._resource_key(queue, record)
        self._note("resource_queue", row_id, f"{queue}:{kind}")
        return ["resource.failed"]

    def _resource_refused(self, queue, record, reason) -> list[str]:
        worker_id, issue_id = self._resource_worker_issue(record)
        _, kind, _ = self._resource_key(queue, record)
        row_id = int(self.db.execute(
            "INSERT INTO resource_queue"
            " (queue, kind, state, worker_id, issue_id, error)"
            " VALUES (%s, %s, 'refused', %s, %s, %s) RETURNING id",
            (queue, kind, worker_id, issue_id,
             reason or str(record.get("reason") or "")),
        ).fetchone()[0])
        self._note("resource_queue", row_id, f"{queue}:{kind}")
        return ["resource.refused"]
