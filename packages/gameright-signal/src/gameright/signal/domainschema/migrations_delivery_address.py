from __future__ import annotations


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger, entry 14; built by
#: GR #2468): the tail composes by discovery in
#: declared landing order — migrations.py reads
#: every `migrations_*` module's ORDER and
#: STATEMENTS — so a migration landing births
#: its own module stating the next order and
#: touches no composition. This fragment stands
#: at 10: the ask fragment (GR #2448) landed at 9
#: while this slice was in flight, and the later
#: lander takes the next free order at its
#: merge-up — a duplicate order is a composition
#: defect, and the tail's order is landing order.
ORDER = 10

#: Direct address's second slice (GR #2271), carried
#: onto a schema that already stands: the delivery's
#: addressee and the surface row's host, in the
#: ensure's idempotent form — the columns added where
#: they stand absent, the references joined deferred
#: in the sender fragment's presence-guarded
#: form (the
#: surfaces table stands in a later table part than
#: deliveries, and the host's target is its own
#: table), the two standing checks widened where
#: their definitions still name the old sets (found
#: by their definitions, never by an assumed name, in
#: the died fragment's form, and re-added under
#: stated names), and the host pair check added where
#: no constraint states it. On a fresh database the
#: spec already carries the whole form and every one
#: of these changes nothing.
STATEMENTS: tuple[str, ...] = (
    "ALTER TABLE deliveries"
    " ADD COLUMN IF NOT EXISTS addressee TEXT",
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'deliveries_addressee_fk'
          AND conrelid = 'deliveries'::regclass
    ) THEN
        ALTER TABLE deliveries
            ADD CONSTRAINT deliveries_addressee_fk
            FOREIGN KEY (addressee) REFERENCES surfaces(key);
    END IF;
END;
$$""",
    "ALTER TABLE surfaces"
    " ADD COLUMN IF NOT EXISTS host TEXT",
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'surfaces_host_fk'
          AND conrelid = 'surfaces'::regclass
    ) THEN
        ALTER TABLE surfaces
            ADD CONSTRAINT surfaces_host_fk
            FOREIGN KEY (host) REFERENCES surfaces(key);
    END IF;
END;
$$""",
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'surfaces'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%chat-only%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%persona%' THEN
        EXECUTE format(
            'ALTER TABLE surfaces DROP CONSTRAINT %I', cname);
        ALTER TABLE surfaces ADD CONSTRAINT surfaces_shape_check
            CHECK (shape IN ('local', 'cloud', 'chat-only', 'persona'));
    END IF;
END $$""",
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'surfaces'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%cardinality%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%persona%' THEN
        EXECUTE format(
            'ALTER TABLE surfaces DROP CONSTRAINT %I', cname);
        ALTER TABLE surfaces ADD CONSTRAINT surfaces_enrolled_check
            CHECK (enrolled_at IS NULL
                OR (credential = 'github-device' AND verifier_hash IS NOT NULL)
                OR (credential = 'cloud-oidc' AND subject IS NOT NULL
                    AND audience IS NOT NULL AND cardinality(repos) > 0)
                OR (shape = 'persona' AND host IS NOT NULL));
    END IF;
END $$""",
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'surfaces'::regclass AND contype = 'c'
          AND pg_get_constraintdef(oid) LIKE '%= (host IS NOT NULL)%'
    ) THEN
        ALTER TABLE surfaces ADD CONSTRAINT surfaces_host_pair
            CHECK ((shape = 'persona') = (host IS NOT NULL));
    END IF;
END $$""",
)
