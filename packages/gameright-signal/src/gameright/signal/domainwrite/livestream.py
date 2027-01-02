from __future__ import annotations

"""**The livestream periods' write side** (GR #3212,
design statement 118 as adopted under GR #3030):
the only write face the ``livestream_periods``
record carries — the Author's activation route's
two acts, an opening and a close.

The opening appends the period's row: its start
stamped by the write, its end standing NULL while
the period stands open, the route that set it
carried as the route's own name, as data. The
schema's partial unique index over the open rows
carries the one-open invariant, so a second opening
while one stands open is refused at the index and
named here in plain words — never two opens for a
reader to adjudicate. The close stamps the open
row's end: a stamp on the row, never a delete, and
the row stands as the record. A close with no
period standing open is refused in plain words
likewise. Each act is one transaction, its notice
fired inside it on the domain channel in the write
side's discipline.

Nothing else writes this table: no page control
stands in any form, and no serve-side setter
exists — the serve's live read derives the mode
from the record at the asking and sets nothing."""


#: The activation route's own name, as the route
#: itself reports it at the write: the signal
#: group's livestream command, the one face the
#: record is written through. It stands on the row
#: as data — the route's name, never a reference.
ACTIVATION_ROUTE = "gameright signal livestream"


class LivestreamRefused(ValueError):
    """An activation act the record refuses: an
    opening while a period already stands open (the
    schema's one-open index is the refusal), or a
    close with no period standing open. The act
    writes nothing; the refusal's words are the
    caller's answer."""


class LivestreamWrites:
    def livestream_open(self, route: str) -> tuple[int, object]:
        """The activation's opening act: the period's
        row appended — start stamped by the write,
        end standing NULL, the route's name carried —
        and the domain channel noticed with the row's
        key, in the act's one transaction. Returns
        the row's id and its stamped start. A period
        already standing open refuses the act whole,
        at the schema's one-open index."""

        def act() -> tuple[int, object]:
            import psycopg

            try:
                row = self.db.execute(
                    "INSERT INTO livestream_periods"
                    " (started_at, route)"
                    " VALUES (now(), %s)"
                    " RETURNING id, started_at",
                    (route,)).fetchone()
            except psycopg.errors.UniqueViolation as exc:
                if exc.diag.constraint_name == (
                        "livestream_periods_one_open"):
                    raise LivestreamRefused(
                        "a livestream period already stands"
                        " open — the record carries one open"
                        " period at a moment, and a second"
                        " activation writes nothing") from exc
                raise
            self._note("livestream_periods", row[0], route)
            return row[0], row[1]

        return self._transact(act)

    def livestream_close(self, route: str) -> tuple[int, object, object]:
        """The activation's closing act: the open
        row's end stamped by the write — a stamp on
        the row, never a delete; the row stands as
        the record — and the domain channel noticed
        with the row's key, in the act's one
        transaction. Returns the row's id, its start
        and its stamped end. No period standing open
        refuses the act whole: there is nothing to
        close."""

        def act() -> tuple[int, object, object]:
            row = self.db.execute(
                "UPDATE livestream_periods"
                " SET ended_at = now()"
                " WHERE ended_at IS NULL"
                " RETURNING id, started_at, ended_at").fetchone()
            if row is None:
                raise LivestreamRefused(
                    "no livestream period stands open —"
                    " there is nothing to close")
            self._note("livestream_periods", row[0], route)
            return row[0], row[1], row[2]

        return self._transact(act)
