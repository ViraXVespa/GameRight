"""The worktree queue's standing read, on the domain
layer: the rows the queue holds (``prepped`` or
``taken``; ``spent`` rows are history), with the
holding worker's name and its Job's finish where
they stand.

The fill that stood here (GR #1958: prepare,
release, cycle — the generic pool's tenancy) retired
at GR #2246: nobody took the prepared trees (zero
takes in the eight hours after the pool stood, GR
#2137's charged reads), and a course's branch and
tree are now born at its dispatch
(``gameright.signal.domaindispatch``), the take
written through the same bridge this module's fill
used. What remains is the read the queue's list
stands on."""

from __future__ import annotations

__all__ = ["read_queue"]


def _split_repo(repo: str) -> tuple[str, str]:
    owner, _, name = str(repo).partition("/")
    return owner, name


def read_queue(db, repo: str) -> list[dict]:
    """The repo's standing worktree_queue rows (state
    ``prepped`` or ``taken``; ``spent`` rows are history),
    with the holding worker's name and its Job's finish
    where they stand."""
    owner, name = _split_repo(repo)
    rows = db.execute(
        "SELECT q.name, q.path, q.state, q.job_id,"
        " q.prepped_at, q.taken_at, w.name,"
        " wr.finished_at"
        " FROM worktree_queue q"
        " JOIN repositories r ON r.id = q.repository_id"
        " LEFT JOIN work_records wr ON wr.id = q.job_id"
        " LEFT JOIN workers w ON w.id = wr.worker_id"
        " WHERE r.owner = %s AND r.name = %s"
        " AND q.state IN ('prepped', 'taken')"
        " ORDER BY q.path, q.prepped_at",
        (owner, name),
    ).fetchall()
    return [
        {
            "repo": repo,
            "name": str(r[0]),
            "path": str(r[1]),
            "state": str(r[2]),
            "job_id": int(r[3]) if r[3] is not None else None,
            "prepped_at": r[4],
            "taken_at": r[5],
            "worker": str(r[6] or ""),
            "job_finished": r[7] is not None,
        }
        for r in rows
    ]
