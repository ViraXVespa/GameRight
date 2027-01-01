"""The owner identity's shape (GR #3074), carried
onto a schema that already stands: the surfaces
table's shape check gains the owner kind's shape,
so the owner identity's record — a registry row of
the owner type, seeded by the apply's own seed —
can stand on a database the spec's widened check
has not reached. The check stands unnamed in the
spec, so the database carries it under its own
name (``surfaces_shape_check``); the fragment
reads the standing definition and replaces it only
where the widened form does not already stand —
on a fresh database the spec states the widened
check and this fragment changes nothing.
"""
from __future__ import annotations

#: This migration's place in the tail's landing
#: order: the enrolment-grain fragment stands at
#: 14, and this fragment takes the next order.
ORDER = 15

STATEMENTS: tuple[str, ...] = (
    """DO $$
DECLARE
    standing text;
BEGIN
    SELECT pg_get_constraintdef(oid) INTO standing
    FROM pg_constraint
    WHERE conname = 'surfaces_shape_check'
      AND conrelid = 'surfaces'::regclass;
    IF standing IS NOT NULL
       AND standing NOT LIKE '%''owner''%' THEN
        ALTER TABLE surfaces
            DROP CONSTRAINT surfaces_shape_check;
        ALTER TABLE surfaces
            ADD CONSTRAINT surfaces_shape_check
            CHECK (shape IN ('local', 'cloud', 'chat-only',
                             'persona', 'owner'));
    END IF;
END;
$$""",
)
