"""The enrolment record's grain (rebuild Step 6a,
GR #2986, on the SQL Design desk's verdict): the
per-surface-name enrolment folds into the per-instance
record.

Three statements, each in the presence-guarded form:
the enrolment record's surface column takes the
foreign key it already conforms to — every standing
row's value names a standing registry row, so no row
moves and no second keying stands beside the text;
the deployment kind stands as a row of surface_types
(the kinds are the standing population, not a closed
set — a kind is data); and the registry's one untyped
row, the deployment surface's instance, takes its
type from that row. On a fresh database each statement
lands the same way and changes nothing else: the
table definition already carries the key, and the
seed already carries the kind.
"""
from __future__ import annotations

#: This migration's place in the tail's landing
#: order: the surface-relations fragment stands at
#: 13, and this fragment takes the next order.
ORDER = 14

STATEMENTS: tuple[str, ...] = (
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'surface_enrolments_surface_fk'
          AND conrelid = 'surface_enrolments'::regclass
    ) THEN
        ALTER TABLE surface_enrolments
            ADD CONSTRAINT surface_enrolments_surface_fk
            FOREIGN KEY (surface) REFERENCES surfaces(key);
    END IF;
END;
$$""",
    "INSERT INTO surface_types (name, shape, credential_forms,"
    " desk_binding, route_forms, setup_population) VALUES"
    " ('deployment', 'local', 'github-device', 'Signal Deployment',"
    " 'events, observations, deliveries-read, deliveries-ack,"
    " claims, state', 'credential, routes, bundle, cadence')"
    " ON CONFLICT (name) DO NOTHING",
    "UPDATE surfaces SET type_id ="
    " (SELECT id FROM surface_types WHERE name = 'deployment')"
    " WHERE key = 'deployment-laptop' AND type_id IS NULL",
)
