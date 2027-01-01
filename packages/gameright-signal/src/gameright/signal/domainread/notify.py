from __future__ import annotations


#: The notification channel the composed tables'
#: changes fire on: a wake-up carrying a key (the
#: changed table's name), never the record.
CHANNEL = "gameright_presentation"


#: The series read's bound, in the journal series'
#: standing form (standing.SERIES_MAX_POINTS): past it
#: the points stride, first and last kept.
_SERIES_MAX_POINTS = 1440


#: The tables the composition reads — the notification
#: set. A write to any of them fires the channel at
#: commit; the prepared state refreshes on the wake.
#: The surfaces registry stands in the set on its own
#: ground (GR #3040, leg 6): its acts are the enrolment
#: derivation's trigger, and the serve's enrolment
#: cycle wakes on the registry's notices as the pages
#: wake on the rest.
NOTIFIED_TABLES: tuple[str, ...] = (
    "repositories",
    "workers",
    "issues",
    "issue_labels",
    "pull_requests",
    "assignments",
    "chains",
    "chain_legs",
    "chain_joints",
    "resource_queue",
    "worktree_queue",
    "work_records",
    "triggers",
    "trigger_fires",
    "flag_stops",
    "sanitized_texts",
    "deliveries",
    "reconciler_corrections",
    "relay_entries",
    "wake_entries",
    "surface_observations",
    "pushes",
    "surfaces",
)


#: The stale age (GR #1365's weighing, carried into
#: this layer from the fold that derived it): an open
#: worker whose last movement stands more than this
#: many seconds behind the record's head moment — the
#: latest movement the workers' record carries — shows
#: no sign of life. The weighing stands as the fold
#: recorded it: the longest silence a live seat showed
#: between its own movements was some forty minutes,
#: and the witness finding's entries stood nine to
#: eleven hours; two hours stands three times the one
#: and well under the other. The mark is a function of
#: the record's contents — the head is the record's own
#: latest movement, never the wall clock — so the
#: prepared state changes only when the record does,
#: and a movement landing on the worker un-ages it at
#: the next refresh: a read of the present, never a
#: sentence on the past.
STALE_AGE_SECONDS = 7200.0


_NOTIFY_FUNCTION = """CREATE OR REPLACE FUNCTION domainread_notify()
RETURNS trigger AS $$
BEGIN
    PERFORM pg_notify('gameright_presentation', TG_TABLE_NAME);
    RETURN NULL;
END;
$$ LANGUAGE plpgsql"""


def _notify_trigger(table: str) -> str:
    return (
        f"DROP TRIGGER IF EXISTS domainread_notify ON {table};\n"
        f"CREATE TRIGGER domainread_notify "
        f"AFTER INSERT OR UPDATE OR DELETE ON {table} "
        f"FOR EACH STATEMENT EXECUTE FUNCTION domainread_notify()"
    )
