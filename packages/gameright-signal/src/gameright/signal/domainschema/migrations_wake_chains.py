from __future__ import annotations


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger, entry 14; built by
#: GR #2468): the tail composes by discovery in
#: declared landing order — migrations.py reads
#: every `migrations_*` module's ORDER and
#: STATEMENTS — so a migration landing births
#: its own module stating the next order and
#: touches no composition.
ORDER = 4

#: The chains amendment's kinds, carried onto a
#: schema that already stands (GR #2138), in the wake
#: migrations' own form: the kind check widened where
#: its standing definition does not yet name the new
#: kinds — the principal's comment landing and the
#: refused claim. The pushes table itself needs no
#: migration entry: the CREATE form above stands it
#: where it stands absent. On a fresh database the
#: widened check already stands and this changes
#: nothing.
STATEMENTS: tuple[str, ...] = (
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'wake_entries'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%blocker-card%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%principal-comment%' THEN
        EXECUTE format(
            'ALTER TABLE wake_entries DROP CONSTRAINT %I', cname);
        ALTER TABLE wake_entries ADD CONSTRAINT wake_entries_kind_check
            CHECK (kind IN ('blocker-card', 'outside-pr',
                'worker-stopped', 'seat-unrefilled',
                'grouping-discharged', 'standing-condition',
                'principal-comment', 'claim-refused'));
    END IF;
END $$""",
)
