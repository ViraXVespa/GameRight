from __future__ import annotations
import json


def _decode_refs(value) -> dict:
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, str) and value.strip():
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except ValueError:
            return {}
    return {}


class DomainServeReads:
    def read_state(self) -> dict:
        """The prepared state document, from the read
        layer alone (domainread.read_state)."""
        from .. import domainread

        db = self._connect()
        try:
            return domainread.read_state(db)
        finally:
            db.close()

    def state_generation(self) -> int | None:
        """The standing presentation's generation alone,
        from the read layer alone (domainread.read_generation)
        — the conditional read's check (GR #2420, slice 1),
        answered without fetching the composed document."""
        from .. import domainread

        db = self._connect()
        try:
            return domainread.read_generation(db)
        finally:
            db.close()

    def read_series(self, now: float) -> dict:
        """The samples series for one state answer, from
        the read layer alone (domainread.read_series) —
        the sibling read that rides the answer beside
        the composed document, never inside it. A failed
        series read never fails the state read: the
        answer carries the window's empty frame, and the
        surface reads the absence as it stands."""
        from .. import domainread

        db = self._connect()
        try:
            return domainread.read_series(db, now)
        except Exception:
            return {"t0": (now - 600.0) * 1000.0,
                    "t1": now * 1000.0, "pts": []}
        finally:
            db.close()

    def pr_verdict(self, owner: str, name: str, number: int) -> dict:
        from .. import domainread

        db = self._connect()
        try:
            return domainread.pr_verdict(db, owner, name, number)
        finally:
            db.close()

    def claims(self) -> list[dict]:
        """The standing claims, composed from the read
        layer's issue standing: every claimed issue with
        its holder and its holder's desk — the derivation
        GR #1729 settled, read off the settled tables."""
        db = self._connect()
        try:
            rows = db.execute(
                "SELECT r.owner || '/' || r.name AS repo, i.number,"
                " i.claimed_by_name AS worker, w.desk_name AS desk,"
                " i.claimed_at"
                " FROM standing_issues i"
                " JOIN repositories r ON r.id = i.repository_id"
                " LEFT JOIN standing_workers w ON w.id = i.claimed_by"
                " WHERE i.is_claimed"
                " ORDER BY i.claimed_at").fetchall()
        finally:
            db.close()
        return [
            {"repo": repo, "number": number, "worker": worker,
             "desk": desk,
             "taken_at": claimed_at.timestamp() if claimed_at else None}
            for repo, number, worker, desk, claimed_at in rows
        ]

    def deliveries(self, desk: str | None) -> list[dict]:
        """The outbox rows standing undelivered, for one
        desk or every desk — the wake form's one question,
        on the domain deliveries table."""
        db = self._connect()
        try:
            if desk:
                rows = db.execute(
                    "SELECT id, desk, kind, summary, refs, created_at"
                    " FROM deliveries WHERE desk = %s"
                    " AND delivered_at IS NULL ORDER BY id",
                    (desk,)).fetchall()
            else:
                rows = db.execute(
                    "SELECT id, desk, kind, summary, refs, created_at"
                    " FROM deliveries WHERE delivered_at IS NULL"
                    " ORDER BY id").fetchall()
        finally:
            db.close()
        return [
            {"id": row_id, "desk": desk_name, "kind": kind,
             "summary": summary, "refs": _decode_refs(refs),
             "created_at": created_at.timestamp() if created_at else None}
            for row_id, desk_name, kind, summary, refs, created_at in rows
        ]

    def ack_deliveries(self, ids: list[int], desk: str | None = None) -> int:
        """Mark outbox rows delivered — the wake form's
        acknowledgement, on the domain table, optionally
        scoped to one desk."""
        if not ids:
            return 0
        db = self._connect()
        try:
            if desk:
                marked = db.execute(
                    "UPDATE deliveries SET delivered_at = now()"
                    " WHERE id = ANY(%s) AND desk = %s"
                    " AND delivered_at IS NULL",
                    (list(ids), desk)).rowcount
            else:
                marked = db.execute(
                    "UPDATE deliveries SET delivered_at = now()"
                    " WHERE id = ANY(%s) AND delivered_at IS NULL",
                    (list(ids),)).rowcount
            db.commit()
            return int(marked)
        finally:
            db.close()
