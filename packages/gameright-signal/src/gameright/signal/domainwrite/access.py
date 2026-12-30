from __future__ import annotations

"""**The serve's access record** (GR #2760): the write
side's carriage of the serve's verified acts on the
routes the layer recorded nowhere — a publication, a
deliveries read, a claims read, a signed state read —
as rows in ``serve_access``, one row per act naming the
route, the presenting surface's verified key, and the
moment, with the publication's event type as the row's
detail.

The record is the publisher stamp's home: the serve
verifies the publishing surface at the write route's
gate, and the stamp stands on the publication's own
record here — not as a column on the rows a publication
writes, which stand rewritten by many writers across
their lives and would carry at most their last writer
as a false whole. The surface-activity read
(``standing_surface_activity``) derives each recorded
route's acts and last act from these rows."""


class AccessWrites:
    def serve_access(self, surface: str, route: str,
                     detail: str = "") -> list[str]:
        """One verified serve act's row in the access
        record: the route, the surface the serve
        verified at the act's gate, and — for a
        publication — the event type it carried."""

        def act() -> list[str]:
            self.db.execute(
                "INSERT INTO serve_access (surface, route, detail)"
                " VALUES (%s, %s, %s)",
                (surface, route, detail))
            return ["serve_access"]

        return self._transact(act)
