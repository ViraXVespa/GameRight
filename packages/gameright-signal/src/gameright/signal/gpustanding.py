"""The GPU section's standing rows (GR #1663).

An append of a ``gpu.*`` event projects the channel the fold
already derives (``note_gpu``, ``gpu_section``). ``GET /state``
reads these rows. It does not fold the events log.

The step runs in append order. The fold sorts by
``occurred_at`` and then seq before it steps. A corpus
appended in that order agrees with the fold. The rows
accumulate every projected event; they are not a fresh
window fold. A journal whose rows were never derived is
replayed once by the prime (GR #1690, standing.prime),
through this same step.
"""

from __future__ import annotations

import json

from .statefold import gpu_section, note_gpu


def ensure_gpu(c) -> None:
    """The channel's rows: one per job, one per alias, and
    the idle and queue-read facts. Both stores use this SQL.
    """
    c.exec(
        """
        CREATE TABLE IF NOT EXISTS standing_gpu (
            kind TEXT NOT NULL,
            skey TEXT NOT NULL,
            ord INTEGER NOT NULL DEFAULT 0,
            body TEXT NOT NULL,
            PRIMARY KEY (kind, skey)
        )
        """
    )


def project_gpu(c, event: dict) -> None:
    """Project one appended event onto the GPU rows.

    The caller is inside the append's transaction. A
    non-gpu event does not touch the rows. This does not
    commit and does not read the events log.
    """
    raw = str(event.get("type") or "").replace("_", ".")
    if not raw.startswith("gpu."):
        return
    jobs, alias, idle, read = _load(c)
    idle, read = note_gpu(jobs, alias, idle, read, event)
    _save(c, jobs, alias, idle, read)


def read_gpu(c) -> dict:
    """The page's gpu section from the rows, derived the
    way the fold's record derives it. No events scan.
    """
    jobs, _alias, idle, read = _load(c)
    if not jobs and idle is None and read is None:
        return {
            "jobs": {},
            "tenant": None,
            "staged": [],
            "idle": None,
            "rest": True,
            "held": False,
            "queueRead": None,
        }
    return gpu_section(jobs, idle, read)


def _load(c):
    jobs = {}
    for key, body in c.all(
        "SELECT skey, body FROM standing_gpu"
        " WHERE kind = 'job' ORDER BY ord, skey"
    ):
        jobs[key] = json.loads(body)
    alias = {}
    for key, body in c.all(
        "SELECT skey, body FROM standing_gpu WHERE kind = 'alias'"
    ):
        alias[key] = json.loads(body)
    idle_row = c.one(
        "SELECT body FROM standing_gpu"
        " WHERE kind = 'idle' AND skey = ''"
    )
    read_row = c.one(
        "SELECT body FROM standing_gpu"
        " WHERE kind = 'read' AND skey = ''"
    )
    idle = json.loads(idle_row[0]) if idle_row else None
    read = json.loads(read_row[0]) if read_row else None
    return jobs, alias, idle, read


def _save(c, jobs: dict, alias: dict, idle, read) -> None:
    c.exec("DELETE FROM standing_gpu")
    for i, (key, job) in enumerate(jobs.items()):
        c.exec(
            "INSERT INTO standing_gpu (kind, skey, ord, body)"
            " VALUES ('job', ?, ?, ?)",
            (key, i, json.dumps(job)),
        )
    for key, entry in alias.items():
        c.exec(
            "INSERT INTO standing_gpu (kind, skey, ord, body)"
            " VALUES ('alias', ?, 0, ?)",
            (key, json.dumps(entry)),
        )
    if idle is not None:
        mini = {"occurred_at": idle.get("occurred_at"),
                "summary": idle.get("summary") or ""}
        c.exec(
            "INSERT INTO standing_gpu (kind, skey, ord, body)"
            " VALUES ('idle', '', 0, ?)",
            (json.dumps(mini),),
        )
    if read is not None:
        c.exec(
            "INSERT INTO standing_gpu (kind, skey, ord, body)"
            " VALUES ('read', '', 0, ?)",
            (json.dumps(read),),
        )
