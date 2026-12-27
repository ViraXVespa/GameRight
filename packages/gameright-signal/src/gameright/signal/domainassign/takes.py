from __future__ import annotations


def take_resource_entry(db, queue: str, *, worker_id: int | None = None,
                        issue_id: int | None = None) -> dict | None:
    """The resource take as its own act: the next queued
    entry in the named queue standing for the named
    worker (or naming none), standing 'started',
    committed — or None when no entry stands. The
    worker and issue the entry is stamped with are the
    act's own when named, else the entry's standing
    worker and no issue."""
    try:
        row = db.execute(
            """
            UPDATE resource_queue
            SET state = 'started',
                started_at = clock_timestamp(),
                worker_id = COALESCE(%(worker)s::bigint, worker_id),
                issue_id = %(issue)s::bigint
            WHERE id = (
                SELECT id FROM resource_queue
                WHERE queue = %(queue)s AND state = 'queued'
                  AND (%(worker)s::bigint IS NULL OR worker_id IS NULL
                       OR worker_id = %(worker)s::bigint)
                ORDER BY queued_at, id
                LIMIT 1
                FOR UPDATE SKIP LOCKED
            )
            RETURNING id, worker_id, issue_id
            """,
            {"queue": queue, "worker": worker_id,
             "issue": issue_id},
        ).fetchone()
        if row is None:
            db.rollback()
            return None
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass
        raise
    return {"id": row[0], "worker_id": row[1], "issue_id": row[2]}
