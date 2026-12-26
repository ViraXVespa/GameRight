from __future__ import annotations
from .notify import CHANNEL
from .panels import PANELS, READ_ACTS


def apply_read_layer(db) -> None:
    """Stand the read layer on a Postgres connection
    holding the domain schema: the acts of
    :data:`READ_ACTS`, in order, each committed before
    the next begins (GR #1889) — a failure rolls its
    own act back and leaves the acts before it
    standing, where the one-transaction form this
    replaces rolled the whole standing back; the
    statements are idempotent re-statements, so a
    re-run completes the layer, and the refresh
    record stands only with the completed standing,
    as it did. The prepared state is built WITH DATA
    as it stands, and its first refresh record stands
    with it, so a record underlies every prepared
    state a surface draws. The connection is the
    caller's; this build stands no store of its own
    over it."""
    try:
        for act in READ_ACTS:
            for statement in act:
                db.execute(statement)
            db.commit()
        db.execute(
            "INSERT INTO presentation_refreshes (keys, form)"
            " VALUES (%s, 'build')",
            (["apply"],),
        )
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass  # a lost connection has nothing to roll
            # back; the original failure is the record
        raise


def refresh_presentation(db, keys=()) -> dict:
    """Refresh the prepared state whole, and record the
    refresh: every materialized view recomputed by the
    database from its own definition — concurrently, so
    a draw never waits on the refresh — the panels
    first and the composed state last, then the
    refresh's record standing in
    ``presentation_refreshes`` with the keys that drove
    it. Returns the record as it stands, with the
    panels this cycle deferred named in its
    ``deferred`` — empty when the refresh completed
    whole.

    The connection must stand in autocommit: a
    concurrent refresh runs outside any transaction,
    as the mechanism requires. A view whose concurrent
    refresh the database refuses (its unique index
    disturbed) falls back to the plain form, and the
    record names the fallback — the prepared state
    still stands current, and the record says how it
    got there. A view that does not stand at this
    moment (undefined-table: the read layer's own
    re-application drops and recreates the panels it
    reshapes, and a cycle in flight across the drop
    meets the gap) defers instead of failing the
    cycle: the remaining panels refresh, the record's
    form names the deferral, and the caller's pending
    keys stand for the retry that recomposes the
    panel when it stands again (GR #1891 — the frozen
    census stood on a cycle this class ended)."""
    keys = sorted({str(key) for key in keys})
    form = "concurrent"
    deferred: list[str] = []
    for name, _, _ in PANELS:
        try:
            db.execute(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {name}")
        except Exception as exc:
            state = getattr(exc, "sqlstate", None)
            if state == "42P01":
                deferred.append(name)
                continue
            if state != "55000":
                raise
            form = "plain"
            try:
                db.execute(f"REFRESH MATERIALIZED VIEW {name}")
            except Exception as exc2:
                if getattr(exc2, "sqlstate", None) != "42P01":
                    raise
                deferred.append(name)
    if deferred:
        form = "deferred"
    row = db.execute(
        "INSERT INTO presentation_refreshes (keys, form)"
        " VALUES (%s, %s)"
        " RETURNING generation, refreshed_at, keys, form",
        (keys, form),
    ).fetchone()
    return {
        "generation": row[0],
        "refreshed_at": row[1],
        "keys": list(row[2]),
        "form": row[3],
        "deferred": deferred,
    }


class PresentationRefresher:
    """The refresh's standing form in the serve's
    neighbourhood: a listener on the notification
    channel, waking on the writes' notices and
    refreshing the prepared state they name.

    The refresher owns its connection and stands it in
    autocommit — listening and concurrent refresh both
    live outside transactions. Notices accumulate as
    keys between cycles: a burst of writes under one
    wake is one refresh, its record naming every table
    the burst touched. The cycle is the caller's to
    drive (the serve's loop, a test, a command): poll
    for notices, then refresh what stands pending.

    The pending keys stand until a refresh completes
    whole (GR #1891): a cycle the database defers —
    a panel not standing at that moment — leaves its
    keys standing for the next cycle's retry, and a
    cycle that fails outright leaves them standing
    too, its error the caller's to survive. Nothing a
    failed or deferred cycle carried is cleared."""

    def __init__(self, db):
        db.autocommit = True
        self.db = db
        self._pending: set[str] = set()

    def listen(self) -> None:
        """Stand the listener on the channel."""
        self.db.execute(f"LISTEN {CHANNEL}")

    def mark(self, *keys: str) -> None:
        """Stand keys pending without a notice: a
        (re)stand of the ear (the serve's loop, on its
        first stand and every recovery) marks its
        stand, so the state recomposes whole — notices
        fired while no ear stood are lost by the
        channel's nature, and the stand's refresh is
        what closes that window. The refresh's record
        carries the mark among its keys, naming why it
        ran."""
        self._pending.update(str(key) for key in keys)

    def poll(self, timeout: float = 0.0) -> list[str]:
        """Collect the notices standing on the channel,
        waiting up to ``timeout`` seconds for the first:
        their keys join the pending set, and the keys
        this call gathered stand returned."""
        gathered = []
        for notice in self.db.notifies(timeout=timeout):
            gathered.append(notice.payload)
            self._pending.add(notice.payload)
        return gathered

    @property
    def pending(self) -> list[str]:
        """The keys standing unrefreshed."""
        return sorted(self._pending)

    def refresh_pending(self) -> dict | None:
        """Refresh the prepared state for the keys
        standing pending, if any stand: the refresh's
        record, or None when no notice has landed since
        the last refresh. The keys clear only when the
        refresh completes whole — a deferred cycle
        keeps them standing for the retry."""
        if not self._pending:
            return None
        record = refresh_presentation(self.db, self._pending)
        if not record["deferred"]:
            self._pending.clear()
        return record
