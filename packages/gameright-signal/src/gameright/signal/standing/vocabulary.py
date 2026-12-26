from __future__ import annotations


#: The series read's bound (GR #1690): the samples stand one
#: per appended event, and the read that returns them whole
#: grows with the journal — the deployment's read crossed
#: 400,000 points and a ~30 MB body. The read strides its
#: points to at most this many, first and last kept: the
#: chart's shape stands, the body is bounded.
SERIES_MAX_POINTS = 1440


#: The worker-silence measure's bound (GR #1690): the
#: journal panel carries how long worker traffic has been
#: silent, read off the standing rows — the latest worker
#: movement against the log's own head. Silence past this
#: bound, while the journal itself still moves, is the
#: named state ``workerSilent``: an absence read off the
#: one source, not inferred per consumer.
WORKER_SILENCE_SECONDS = 1800.0


#: One prime chunk's events (GR #1690): the replay commits
#: per chunk, so an interrupted prime leaves a self-
#: consistent prefix standing and its resume re-derives
#: whole — the record is written only by a completed prime.
PRIME_CHUNK = 10000


class _DB:
    def __init__(self, db, postgres: bool):
        self.db = db
        self.pg = postgres

    def q(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.pg else sql

    def exec(self, sql: str, params: tuple = ()):
        return self.db.execute(self.q(sql), params)

    def one(self, sql: str, params: tuple = ()):
        return self.exec(sql, params).fetchone()

    def all(self, sql: str, params: tuple = ()):
        return self.exec(sql, params).fetchall()


def _as_dict(event) -> dict:
    if isinstance(event, dict):
        return event
    return event.to_dict()
