"""The desk-for relation's reference (GR #2795),
carried onto a schema that already stands: the
relation table itself stands in the surfaces table
spec, which the apply carries whole in its
IF-NOT-EXISTS form; this fragment joins the
subject's reference to the registry, deferred
because the relation and its target stand in the
same table part, in the presence-guarded form the
address fragment (ORDER 10) set. On a fresh
database the join lands the same way and changes
nothing else."""
from __future__ import annotations

#: This migration's place in the tail's landing
#: order: the surface-instance migration stands at
#: 12, and this fragment takes the next order.
ORDER = 13

STATEMENTS: tuple[str, ...] = (
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'surface_relations_subject_fk'
          AND conrelid = 'surface_relations'::regclass
    ) THEN
        ALTER TABLE surface_relations
            ADD CONSTRAINT surface_relations_subject_fk
            FOREIGN KEY (subject_key) REFERENCES surfaces(key);
    END IF;
END;
$$""",
)
