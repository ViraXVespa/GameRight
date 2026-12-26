from __future__ import annotations
import json
from .schema import COMPONENT_SEED


class TypedStoreDesks:
    def register_desk(self, desk: str, chat_id: str) -> None:
        with self._lock:
            self._exec(
                "INSERT INTO typed_desks (desk, chat_id) VALUES (?, ?)"
                " ON CONFLICT (desk) DO UPDATE SET chat_id = excluded.chat_id",
                (desk, chat_id),
            )
            self._commit()

    def desk_chat(self, desk: str) -> str | None:
        with self._lock:
            row = self._exec(
                "SELECT chat_id FROM typed_desks WHERE desk = ?", (desk,)
            ).fetchone()
            self._close_read()
        return str(row[0]) if row and row[0] else None

    def desks(self) -> list[dict]:
        with self._lock:
            rows = self._exec("SELECT desk, chat_id FROM typed_desks ORDER BY desk").fetchall()
            self._close_read()
        return [{"desk": str(d), "chat_id": str(c)} for d, c in rows]

    def add_delivery(self, *, desk: str, kind: str, summary: str,
                     refs: dict, at: float, chat_id: str = "") -> int:
        """Write one delivery row: the wake's carrier in the
        re-derived form. The chat the platform addresses is
        resolved from the desk registry at write time and
        stands on the row, so the row is the whole delivery
        fact."""
        chat = chat_id or self.desk_chat(desk) or ""
        sql = (
            "INSERT INTO typed_deliveries (desk, chat_id, kind, summary, refs,"
            " created_at, delivered_at) VALUES (?, ?, ?, ?, ?, ?, NULL)"
        )
        params = (desk, chat, kind, summary,
                  json.dumps(refs or {}, sort_keys=True), float(at))
        with self._lock:
            if self._pg:
                row = self._exec(sql + " RETURNING id", params).fetchone()
                self._commit()
                return int(row[0])
            cur = self._exec(sql, params)
            self._commit()
            return int(cur.lastrowid)

    def undelivered(self, desk: str | None = None) -> list[dict]:
        sql = ("SELECT id, desk, chat_id, kind, summary, refs, created_at"
               " FROM typed_deliveries WHERE delivered_at IS NULL")
        params: tuple = ()
        if desk is not None:
            sql += " AND desk = ?"
            params = (desk,)
        sql += " ORDER BY id"
        with self._lock:
            rows = self._exec(sql, params).fetchall()
            self._close_read()
        return [
            {"id": int(i), "desk": d, "chat_id": c, "kind": k, "summary": s,
             "refs": json.loads(r or "{}"), "created_at": float(at or 0.0)}
            for i, d, c, k, s, r, at in rows
        ]

    def mark_delivered(self, ids: list[int], at: float) -> int:
        marked = 0
        with self._lock:
            for delivery_id in ids:
                cur = self._exec(
                    "UPDATE typed_deliveries SET delivered_at = ?"
                    " WHERE id = ? AND delivered_at IS NULL",
                    (float(at), int(delivery_id)),
                )
                marked += int(cur.rowcount or 0)
            self._commit()
        return marked

    def record_evaluation(self, component: str, *, at: float, outcome: str,
                          detail: str = "", dead_letters: int = 0) -> None:
        """One evaluation's outcome, standing in the store:
        ``ok``, ``refused`` (the read it stood on carried
        unreadable rows), or ``failed``. A component whose
        evaluations stop is read from this table's silence
        against its cadence — the evaluation's health is the
        store's fact, not an auditor's inference."""
        with self._lock:
            self._exec(
                "INSERT INTO typed_evaluations (component, at, outcome, detail,"
                " dead_letters) VALUES (?, ?, ?, ?, ?)",
                (component, float(at), outcome, detail, int(dead_letters)),
            )
            self._commit()

    def last_evaluation(self, component: str) -> dict | None:
        with self._lock:
            row = self._exec(
                "SELECT at, outcome, detail, dead_letters FROM typed_evaluations"
                " WHERE component = ? ORDER BY id DESC LIMIT 1",
                (component,),
            ).fetchone()
            self._close_read()
        if row is None:
            return None
        return {"at": float(row[0]), "outcome": str(row[1]),
                "detail": str(row[2]), "dead_letters": int(row[3])}

    def unreadable_rows(self, component: str) -> int:
        """The unreadable rows standing against a component's
        evaluations — the poison-event class of GR #1562,
        counted in the store rather than retried in silence."""
        with self._lock:
            row = self._exec(
                "SELECT COALESCE(SUM(dead_letters), 0) FROM typed_evaluations"
                " WHERE component = ?",
                (component,),
            ).fetchone()
            self._close_read()
        return int(row[0] or 0)

    def register_component(self, name: str, kind: str, detail: str = "") -> None:
        with self._lock:
            self._exec(
                "INSERT INTO typed_components (name, kind, detail) VALUES (?, ?, ?)"
                " ON CONFLICT (name) DO UPDATE SET kind = excluded.kind,"
                " detail = excluded.detail",
                (name, kind, detail),
            )
            self._commit()

    def seed_components(self) -> None:
        """Stand the registry's seed: the re-derivation's
        component set. Idempotent — a standing row's edited
        detail is the deployment's, and the seed does not
        overwrite it."""
        with self._lock:
            for name, kind, detail in COMPONENT_SEED:
                self._exec(
                    "INSERT INTO typed_components (name, kind, detail)"
                    " VALUES (?, ?, ?) ON CONFLICT (name) DO NOTHING",
                    (name, kind, detail),
                )
            self._commit()

    def components(self) -> list[dict]:
        with self._lock:
            rows = self._exec(
                "SELECT name, kind, detail FROM typed_components ORDER BY name"
            ).fetchall()
            self._close_read()
        return [{"name": str(n), "kind": str(k), "detail": str(d)} for n, k, d in rows]

    def drawn_set(self) -> dict:
        """The drawn set, derived from the store's registry —
        GR #1560's mechanism rule: the page's census successor
        reads the components and desks the store carries,
        never an enumeration taken by hand."""
        return {"components": self.components(), "desks": self.desks()}
