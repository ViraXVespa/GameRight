from __future__ import annotations

import threading


def start_ear(serve, stop: threading.Event, *, name: str,
              application_name: str, channels: tuple,
              cycle) -> threading.Thread:
    """One estate cycle's standing ear, in the enrolment
    cycle's form (GR #3040, leg 6 — the wake listener's
    ear, GR #2687, beside it): a thread standing its own
    connection outside the read bound, in autocommit,
    renamed at its stand (GR #1692), ear on the cycle's
    channels. At its stand the thread runs one cycle
    before it listens — the stand-up re-read that makes
    the record whole for the movements that landed while
    no serve stood — and a movement landing while the
    serve stands down is carried by the next stand's
    pass, never lost: wake-and-reread is what makes the
    dark interval safe (the Author's maintenance ruling,
    GR #3040). No cadence stands under the ear: the
    bounded wait is the driver's, and its expiry derives
    nothing.

    Every notice on the cycle's channels is its trigger,
    as the consumer form's pending set was: the cycle
    re-reads the standing state the notices name, and a
    burst gathers into the driver's buffer while a cycle
    runs, read on the loop's next turn.

    The loop survives its cycles in the sampler's form:
    a cycle's failure closes the cycle, never the thread
    — the write connection stands rolled back, and the
    next notice retries the pass. A failure of the ear
    itself closes the connection and re-stands it on the
    next turn, as the wake listener's ear does. Nothing
    ends the thread but the stop.

    ``application_name`` and ``channels`` are the calling
    module's own constants, never data: they stand in the
    stand's statements as the enrolment ear's stand in
    its own."""

    def guarded() -> None:
        try:
            cycle()
        except Exception:
            try:
                serve._write_db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the next cycle retries

    def run() -> None:
        conn = None
        try:
            while not stop.is_set():
                try:
                    if conn is None:
                        conn = serve._connect(bound=False)
                        conn.autocommit = True
                        conn.execute(
                            "SET application_name TO '"
                            + application_name + "'")
                        for channel in channels:
                            conn.execute(f"LISTEN {channel}")
                        guarded()
                    notices = list(conn.notifies(timeout=5.0))
                    if notices:
                        guarded()
                except Exception:
                    if conn is not None:
                        try:
                            conn.close()
                        except Exception:
                            pass
                    conn = None
                    stop.wait(1.0)
        finally:
            if conn is not None:
                conn.close()

    thread = threading.Thread(target=run, daemon=True, name=name)
    thread.start()
    return thread


def dict_rows(db, sql, params=()):
    """The acting connection's rows as dicts — the
    consumer framework's read form (WakeReread._rows),
    carried for the estate cycles: the layer's views
    name their columns, and a cycle's body reads its
    rows by those names. The caller holds the write
    lock and closes the read's transaction in its
    cycle's stated form."""
    from psycopg.rows import dict_row

    with db.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def dict_row(db, sql, params=()):
    """One acting read's row, or None where it stands
    empty — dict_rows' single form."""
    rows = dict_rows(db, sql, params)
    return rows[0] if rows else None
