from __future__ import annotations
from .vocabulary import _DB


def _ensure_census_trigger(c: _DB, migrate: bool = True) -> None:
    if c.pg:
        c.exec(
            """
            CREATE OR REPLACE FUNCTION journal_census_bump()
            RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                INSERT INTO journal_census
                    (id, events_total, head_seq, last_type, last_at)
                VALUES (1, 1, NEW.seq, '', NULL)
                ON CONFLICT (id) DO UPDATE SET
                    events_total = journal_census.events_total + 1,
                    head_seq = GREATEST(journal_census.head_seq, NEW.seq);
                RETURN NEW;
            END $$
            """
        )
        # The trigger's re-statement is a migration, not an
        # ensure (GR #1685): the DROP takes the events
        # table's exclusive lock, which any open reader
        # transaction blocks without bound, so it runs only
        # on the open's migration window. The function above
        # is replaced at every ensure — the trigger calls it
        # by name, and replacing it takes no lock on events.
        if migrate:
            c.exec("DROP TRIGGER IF EXISTS events_census_ins ON events")
            c.exec(
                """
                CREATE TRIGGER events_census_ins
                AFTER INSERT ON events
                FOR EACH ROW EXECUTE FUNCTION journal_census_bump()
                """
            )
        return
    c.exec(
        """
        CREATE TRIGGER IF NOT EXISTS events_census_ins
        AFTER INSERT ON events
        FOR EACH ROW
        BEGIN
            INSERT INTO journal_census
                (id, events_total, head_seq, last_type, last_at)
            VALUES (1, 1, NEW.seq, '', NULL)
            ON CONFLICT(id) DO UPDATE SET
                events_total = events_total + 1,
                head_seq = MAX(journal_census.head_seq, NEW.seq);
        END
        """
    )


def _seed_census(c: _DB) -> None:
    """One seed when the census row is absent.

    Opening a journal the trigger never counted reads the
    row count once, here, and stores it. A request does not.
    """
    row = c.one("SELECT id FROM journal_census WHERE id = 1")
    if row is not None:
        return
    counted = c.one("SELECT COUNT(*) FROM events")
    head = c.one("SELECT COALESCE(MAX(seq), 0) FROM events")
    c.exec(
        "INSERT INTO journal_census"
        " (id, events_total, head_seq, last_type, last_at)"
        " VALUES (1, ?, ?, '', NULL)",
        (int(counted[0]), int(head[0])),
    )


def census_total(db, *, postgres: bool) -> int:
    row = _DB(db, postgres).one(
        "SELECT events_total FROM journal_census WHERE id = 1"
    )
    return int(row[0]) if row else 0
