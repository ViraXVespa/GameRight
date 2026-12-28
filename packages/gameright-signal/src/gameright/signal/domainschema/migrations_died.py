from __future__ import annotations


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger, entry 14; built by
#: GR #2468): the tail composes by discovery in
#: declared landing order — migrations.py reads
#: every `migrations_*` module's ORDER and
#: STATEMENTS — so a migration landing births
#: its own module stating the next order and
#: touches no composition.
ORDER = 1

#: The launcher's standing, carried onto a schema that
#: already stands (GR #1822): the CREATE form above
#: carries the died standing, its exit-state column, and
#: the pair check for a database stood fresh; a database
#: stood by an earlier build gains them here, in the
#: ensure's own idempotent form — the column added where
#: it stands absent (the twin with it), the standing
#: check widened where its standing definition still
#: names the old set (found by its definition, never by
#: an assumed name), the pair check added where no
#: constraint states it. On a fresh database every one
#: of these stands already true and changes nothing.
STATEMENTS: tuple[str, ...] = (
    "ALTER TABLE workers ADD COLUMN IF NOT EXISTS exit_state TEXT",
    "ALTER TABLE workers_history"
    " ADD COLUMN IF NOT EXISTS exit_state TEXT",
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'workers'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%standing = ANY%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%died%' THEN
        EXECUTE format(
            'ALTER TABLE workers DROP CONSTRAINT %I', cname);
        ALTER TABLE workers ADD CONSTRAINT workers_standing_check
            CHECK (standing IN ('open', 'finished', 'died'));
    END IF;
END $$""",
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'workers'::regclass AND contype = 'c'
          AND pg_get_constraintdef(oid) LIKE '%exit_state%'
    ) THEN
        ALTER TABLE workers ADD CONSTRAINT workers_exit_state_pair
            CHECK ((standing = 'died') = (exit_state IS NOT NULL));
    END IF;
END $$""",
)
