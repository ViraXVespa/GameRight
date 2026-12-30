"""The surface-instance migration (GR #2743's
settlement, GR #2766's build): the kinds stand as the
surface_types table's rows, and the registry's
standing rows are re-read in the instance grain, in
place.

The restatement moves no row and re-keys nothing: the
four standing surfaces take their type from the kind
each key has always named, their display name from the
name the Author knows them by, and the device rows
their recorded login; the five personas take the
persona type and their own names, their hosts standing
as they stood. Bindings, enrolment stamps, deliveries
and attribution stand exactly as they stood — the
migration writes only the new grain's columns, and
only where they stand empty. A standing row outside
the settlement's population takes no type here: its
type_id stands null until its next declaration names
one, the migration inventing no kind the settlement
did not settle.

The type reference joins in the presence-guarded form,
and two partial unique indexes stand behind the
registry's cross-row refusal: an attested identity —
the OIDC subject, the device binding — stands on at
most one row of a type.
"""
from __future__ import annotations

from .tables_surfaces import (
    PERSONA_DISPLAY_NAMES, SURFACE_LOGINS, _TYPES_SEED)

#: This migration's place in the tail's landing order.
ORDER = 12

_TYPE_FOR_KEY = (
    "UPDATE surfaces SET type_id ="
    " (SELECT id FROM surface_types WHERE name = surfaces.key)"
    " WHERE key IN ('muse', 'grok-cli', 'grok-build', 'grok-bot')"
    " AND type_id IS NULL"
)

_TYPE_FOR_PERSONAS = (
    "UPDATE surfaces SET type_id ="
    " (SELECT id FROM surface_types WHERE name = 'persona')"
    " WHERE shape = 'persona' AND type_id IS NULL"
)

_NAME_FOR_STANDING = (
    "UPDATE surfaces SET display_name = desk"
    " WHERE key IN ('muse', 'grok-cli', 'grok-build', 'grok-bot')"
    " AND display_name = ''"
)

_NAME_FOR_PERSONAS: tuple[str, ...] = tuple(
    f"UPDATE surfaces SET display_name = '{name}'"
    f" WHERE key = '{key}' AND display_name = ''"
    for key, name in PERSONA_DISPLAY_NAMES.items()
)

_LOGIN_FOR_STANDING: tuple[str, ...] = tuple(
    f"UPDATE surfaces SET login = '{login}'"
    f" WHERE key = '{key}' AND login IS NULL"
    for key, login in SURFACE_LOGINS.items()
)

_TYPE_REFERENCE = """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'surfaces_type_id_fkey'
    ) THEN
        ALTER TABLE surfaces
            ADD CONSTRAINT surfaces_type_id_fkey
            FOREIGN KEY (type_id) REFERENCES surface_types(id);
    END IF;
END $$"""

STATEMENTS: tuple[str, ...] = (
    _TYPES_SEED[0],
    _TYPE_FOR_KEY,
    _TYPE_FOR_PERSONAS,
    _NAME_FOR_STANDING,
    *_NAME_FOR_PERSONAS,
    *_LOGIN_FOR_STANDING,
    _TYPE_REFERENCE,
    "CREATE UNIQUE INDEX IF NOT EXISTS surfaces_type_subject"
    " ON surfaces (type_id, subject) WHERE subject IS NOT NULL",
    "CREATE UNIQUE INDEX IF NOT EXISTS surfaces_type_verifier"
    " ON surfaces (type_id, verifier_hash)"
    " WHERE verifier_hash IS NOT NULL",
)
