from __future__ import annotations

from ..envelope.refusals import assignment_steps_pattern


#: This migration's place in the carried-forward
#: tail (GR #2207's ledger; built by GR #2468): the
#: tail composes by discovery in declared landing
#: order — migrations.py reads every `migrations_*`
#: module's ORDER and STATEMENTS — so a migration
#: landing births its own module stating the next
#: order and touches no composition.
ORDER = 16

#: The seven-letter pattern this migration retires,
#: named once as the finder: the standing check is
#: found by its definition carrying this form,
#: never by an assumed name.
_OLD_PATTERN = "^A?C?G?U?I?P?D?$"

#: The assignment step-set's check restated to the
#: ten-letter alphabet on a schema that already
#: stands (GR #3057): the CREATE form in the spec
#: names the ten letters for a database stood fresh
#: (its pattern composed from the envelope grammar's
#: one statement, as the new pattern below is); a
#: database stood by an earlier build gains the
#: restated check here — the standing check found by
#: its definition, dropped and re-stated in the
#: ten-letter form where its definition still names
#: the seven. On a fresh database the restated check
#: already stands and this changes nothing. The
#: history twin carries no check — it takes the
#: column, never the grammar — so only the live
#: table's check is restated.
STATEMENTS: tuple[str, ...] = (
    f"""DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'workers'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%{_OLD_PATTERN}%';
    IF cname IS NOT NULL THEN
        EXECUTE format(
            'ALTER TABLE workers DROP CONSTRAINT %I', cname);
        ALTER TABLE workers ADD CONSTRAINT workers_assignment_steps_check
            CHECK (assignment_steps IS NULL OR
                   (assignment_steps <> '' AND
                    assignment_steps ~ '{assignment_steps_pattern()}'));
    END IF;
END $$""",
)
