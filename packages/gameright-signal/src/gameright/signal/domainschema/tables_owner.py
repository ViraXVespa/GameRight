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
    {
        # A user's interactions (GR #3039, the SQL
        # Design desk's ruled form): one row per
        # interaction of a user's that an ingress
        # driver observed — the Author's own supply
        # first. Its own append-only record, not rows
        # in the worker-observation store: a user's
        # interaction is a different record species —
        # no lifecycle, no liveness, no claim — and
        # the domain sink's landing mints a worker row
        # under its movement, the exact shape the
        # design refuses for the owner (statement 82:
        # a user presence, never a desk or a worker,
        # never enumerated as a chain value). The
        # subject is the recorded identity, by
        # reference — the owner identity record in
        # the surfaces registry's keyspace (GR #3074's
        # gate) — never a literal threaded through
        # derivations; the write side validates at
        # ingress that the stated subject is a
        # user-kind identity and refuses otherwise.
        # The surface she acted on is required; the
        # desk she acted in stands where the act stood
        # in one and NULL where it did not — absence
        # as data, never a fabricated desk. The act's
        # moment stands as its source states it; the
        # row's landed stamp is the write's own.
        # Source states which driver and store the
        # observation came through (the assets
        # record's provenance form), and the
        # interaction's own identity as its source
        # states it dedupes the write, scoped by
        # source where the identity is only
        # source-local: a re-landed interaction
        # writes nothing twice. No content column
        # stands: the row carries the act's metadata
        # — that it happened, whose, where, when,
        # through which driver — never the
        # interaction's body, which stays in its own
        # record (statement 103: ingress conforms;
        # nothing downstream computes on prose).
        # Written once, never rewritten; no twin —
        # the rows are a record, not a standing state.
        "name": "user_interactions",
        "columns": (
            ("id", _IDENTITY),
            ("subject", "TEXT NOT NULL REFERENCES surfaces(key)"),
            ("surface", "TEXT NOT NULL REFERENCES surfaces(key)"),
            ("desk", "TEXT"),
            ("acted_at", "TIMESTAMPTZ NOT NULL"),
            ("landed_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("source", "TEXT NOT NULL"),
            ("source_ref", "TEXT NOT NULL"),
        ),
        "constraints": (
            "UNIQUE (source, source_ref)",
        ),
        "twin": False,
    },
)
