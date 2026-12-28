"""The owner's own rows (GR #2338)."""
from __future__ import annotations
from .vocabulary import _IDENTITY


_TABLES_PART_6 = (
    {
        # The owner's design notes, dropped from the
        # signal page under her login (GR #2338): one
        # row per note, written by the serve in the
        # note's own transaction. The home is derived
        # from the note's own marks at the write and
        # stands on the row; the homing consumer lands
        # the note at that home and records the
        # landing's address back — the homed pair
        # (homed_at, homed_ref) stands or falls
        # together. No agent pass stands in the path:
        # the derivation is the whole processing.
        "name": "owner_notes",
        "columns": (
            ("id", _IDENTITY),
            ("created_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("author", "TEXT NOT NULL"),
            ("body", "TEXT NOT NULL"),
            ("home_repo", "TEXT NOT NULL"),
            ("home_issue", "INTEGER"),
            ("home_kind", "TEXT NOT NULL"),
            ("homed_at", "TIMESTAMPTZ"),
            ("homed_ref", "TEXT"),
        ),
        "constraints": (
            "CHECK (home_kind IN ('card', 'inbox'))",
            "CHECK (home_kind = 'inbox' OR home_issue IS NOT NULL)",
            "CHECK ((homed_at IS NULL) = (homed_ref IS NULL))",
        ),
        "twin": False,
    },
)
