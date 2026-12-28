from __future__ import annotations


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger, entry 14; built by
#: GR #2468): the tail composes by discovery in
#: declared landing order — migrations.py reads
#: every `migrations_*` module's ORDER and
#: STATEMENTS — so a migration landing births
#: its own module stating the next order and
#: touches no composition.
ORDER = 8

#: The delivery's sender (GR #2271, slice 1: the
#: sender stands in the row), on a database that
#: already stands: the column ensure, in the
#: standing idempotent form — on a fresh database
#: the spec already carries the column and this
#: changes nothing — and the reference joined
#: deferred, in the presence-guarded form
#: (GR #2048: the standing read before the alter,
#: never the exception caught after it — the
#: surfaces table stands in a later table
#: part than deliveries, so the reference can
#: stand in no create): the sender is a
#: surfaces-table key, and a row naming a key
#: with no surfaces row behind it is refused by
#: the reference itself. The guarded pair stands
#: or falls together on a fresh database too,
#: where the ensure no-ops and the reference
#: joins once.
STATEMENTS: tuple[str, ...] = (
    "ALTER TABLE deliveries"
    " ADD COLUMN IF NOT EXISTS sender TEXT",
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'deliveries_sender_fk'
          AND conrelid = 'deliveries'::regclass
    ) THEN
        ALTER TABLE deliveries
            ADD CONSTRAINT deliveries_sender_fk
            FOREIGN KEY (sender) REFERENCES surfaces(key);
    END IF;
END;
$$""",
)
