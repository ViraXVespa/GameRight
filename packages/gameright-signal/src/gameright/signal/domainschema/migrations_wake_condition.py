from __future__ import annotations


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger, entry 14; built by
#: GR #2468): the tail composes by discovery in
#: declared landing order — migrations.py reads
#: every `migrations_*` module's ORDER and
#: STATEMENTS — so a migration landing births
#: its own module stating the next order and
#: touches no composition.
ORDER = 3

#: The standing-condition kind, carried onto a schema
#: that already stands (GR #1945–#1948, GR #1951), in
#: the wake migration's own form: the kind check
#: widened where its standing definition does not yet
#: name the kind, and the object check widened beside
#: it — a standing-condition row whose occasion is the
#: composition itself carries no object reference,
#: where every other kind carries exactly one. Each
#: check is found by its definition, never by an
#: assumed name; on a fresh database both widened
#: checks already stand and this changes nothing.
STATEMENTS: tuple[str, ...] = (
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'wake_entries'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%blocker-card%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%standing-condition%' THEN
        EXECUTE format(
            'ALTER TABLE wake_entries DROP CONSTRAINT %I', cname);
        ALTER TABLE wake_entries ADD CONSTRAINT wake_entries_kind_check
            CHECK (kind IN ('blocker-card', 'outside-pr',
                'worker-stopped', 'seat-unrefilled',
                'grouping-discharged', 'standing-condition'));
    END IF;
END $$""",
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'wake_entries'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%num_nonnulls%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%standing-condition%' THEN
        EXECUTE format(
            'ALTER TABLE wake_entries DROP CONSTRAINT %I', cname);
        ALTER TABLE wake_entries
            ADD CONSTRAINT wake_entries_object_check
            CHECK (num_nonnulls(issue_id, pull_request_id,
                worker_id) = 1 OR (kind = 'standing-condition'
                AND num_nonnulls(issue_id, pull_request_id,
                worker_id) <= 1));
    END IF;
END $$""",
)
