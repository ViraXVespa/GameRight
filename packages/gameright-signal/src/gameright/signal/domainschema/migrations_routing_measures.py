from __future__ import annotations


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger; built by GR #2468): the
#: tail composes by discovery in declared landing
#: order — migrations.py reads every `migrations_*`
#: module's ORDER and STATEMENTS — so a migration
#: landing births its own module stating the next
#: order and touches no composition.
ORDER = 18

#: The routing measure's extension to unit grain
#: with the token kinds (GR #3059, on the shape the
#: SQL Design desk verdicted at GR #3056): the CREATE
#: form in the spec states the final shape for a
#: database stood fresh (the unit column, the four
#: kinds as their own nullable columns, the total
#: nullable as the total-only carrier, the checks);
#: a database stood by an earlier build gains the
#: shape here. The columns arrive by the standing
#: IF NOT EXISTS ensures; the total's NOT NULL drops
#: (a kinds-only row states no total, and a total
#: derived from the kinds would be the silent
#: derivation the shape refuses); the one-row-per-
#: job unique the old shape carried is dropped —
#: found by its definition, never by an assumed
#: name — and the two partial unique indexes state
#: the grains' uniqueness in its place (one routing-
#: grain row per queue row; one row per unit per
#: queue row); the new checks are added only where
#: no check of their definition already stands, so
#: a fresh database — whose spec states them — gains
#: no second copy. On a fresh database every
#: statement here is a no-op or a first statement of
#: the index pair, and the shape stands as the spec
#: states it.
STATEMENTS: tuple[str, ...] = (
    "ALTER TABLE routing_measures"
    " ADD COLUMN IF NOT EXISTS unit TEXT",
    "ALTER TABLE routing_measures"
    " ADD COLUMN IF NOT EXISTS cached_input_tokens BIGINT",
    "ALTER TABLE routing_measures"
    " ADD COLUMN IF NOT EXISTS input_tokens BIGINT",
    "ALTER TABLE routing_measures"
    " ADD COLUMN IF NOT EXISTS output_tokens BIGINT",
    "ALTER TABLE routing_measures"
    " ADD COLUMN IF NOT EXISTS reasoning_tokens BIGINT",
    "ALTER TABLE routing_measures"
    " ALTER COLUMN token_cost DROP NOT NULL",
    """DO $$
DECLARE cname TEXT;
BEGIN
    SELECT conname INTO cname
    FROM pg_constraint
    WHERE conrelid = 'routing_measures'::regclass
      AND contype = 'u'
      AND pg_get_constraintdef(oid)
          LIKE 'UNIQUE (worktree_queue_id)';
    IF cname IS NOT NULL THEN
        EXECUTE format(
            'ALTER TABLE routing_measures'
            ' DROP CONSTRAINT %I', cname);
    END IF;
END $$""",
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'routing_measures'::regclass
          AND contype = 'c'
          AND pg_get_constraintdef(oid)
              LIKE 'CHECK ((unit IS NULL) OR (unit = ANY (%'
    ) THEN
        ALTER TABLE routing_measures
            ADD CONSTRAINT routing_measures_unit_check
            CHECK (unit IS NULL OR unit IN
                   ('D', 'U', 'C', 'T', 'A', 'P', 'E',
                    'R', 'I', 'G'));
    END IF;
END $$""",
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'routing_measures'::regclass
          AND contype = 'c'
          AND pg_get_constraintdef(oid)
              LIKE 'CHECK ((cached_input_tokens >= 0)%'
    ) THEN
        ALTER TABLE routing_measures
            ADD CONSTRAINT
                routing_measures_cached_input_check
            CHECK (cached_input_tokens >= 0);
    END IF;
END $$""",
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'routing_measures'::regclass
          AND contype = 'c'
          AND pg_get_constraintdef(oid)
              LIKE 'CHECK ((input_tokens >= 0)%'
    ) THEN
        ALTER TABLE routing_measures
            ADD CONSTRAINT routing_measures_input_check
            CHECK (input_tokens >= 0);
    END IF;
END $$""",
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'routing_measures'::regclass
          AND contype = 'c'
          AND pg_get_constraintdef(oid)
              LIKE 'CHECK ((output_tokens >= 0)%'
    ) THEN
        ALTER TABLE routing_measures
            ADD CONSTRAINT routing_measures_output_check
            CHECK (output_tokens >= 0);
    END IF;
END $$""",
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'routing_measures'::regclass
          AND contype = 'c'
          AND pg_get_constraintdef(oid)
              LIKE 'CHECK ((reasoning_tokens >= 0)%'
    ) THEN
        ALTER TABLE routing_measures
            ADD CONSTRAINT
                routing_measures_reasoning_check
            CHECK (reasoning_tokens >= 0);
    END IF;
END $$""",
    "CREATE UNIQUE INDEX IF NOT EXISTS"
    " routing_measures_routing_grain"
    " ON routing_measures (worktree_queue_id)"
    " WHERE unit IS NULL",
    "CREATE UNIQUE INDEX IF NOT EXISTS"
    " routing_measures_unit_grain"
    " ON routing_measures (worktree_queue_id, unit)"
    " WHERE unit IS NOT NULL",
)
