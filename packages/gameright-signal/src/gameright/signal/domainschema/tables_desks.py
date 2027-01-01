"""The desk enrolment records and the identity
assets record (GR #3074), in the forms the SQL
Design desk's verdict states (its review of
2027-01-01): registration and enrolment kept apart,
the mode's default carried by absence, the exclusion
the only counter-control, and the assets' subject a
registry key under a foreign key.

The enrolment facts stand as append-only records in
the surface enrolment record's manner (GR #2851):
rows written once, never rewritten, standing derived
in the read layer — no twin stands beside any of
them, because a record's past forms are its earlier
rows, not versions of a standing row. Four records
carry the derivation's inputs:

- ``desk_parents`` — the desk's registration: one
  row stating a desk and its parent surface. The
  standing link is the latest stated row per desk; a
  withdrawn row closes the registration. A desk with
  no stated link derives nothing.
- ``desk_parent_modes`` — a parent's enrolment
  mode, ``opt-in`` or ``automatic``, stated as data.
  The standing mode is the latest row per parent;
  a parent with no row reads as ``opt-in`` — the
  default is the record's absence, never a row the
  default itself would have to stand.
- ``desk_opt_ins`` — a desk's opt-in under an
  opt-in parent, and its withdrawal, in the same
  append-only form.
- ``desk_exclusions`` — the counter-control: an
  excluded desk stands out under either mode, and
  the exclusion lifts by a lifted row of its own,
  never by editing the desk's link or the parent's
  mode.

The assets record, ``identity_assets``: one row per
fetched asset — its subject a registry key under a
foreign key to the surfaces registry (a surface, a
persona, or the owner identity, which stands as its
own record in that keyspace), its kind (a vendor
mark, a GitHub avatar), its media type, its bytes,
and its provenance as a pair on the row: the source
it was fetched from and the bytes' digest. Written
once, never rewritten; standing is derived in the
read layer as the latest per subject and kind, by
fetched_at and then by row id. The bytes-in-row
form is bounded to its class — vendor marks and
avatars at kilobyte scale; no timed refresher
stands over the record: a refresh appends new rows,
riding an act.
"""
from __future__ import annotations
from .vocabulary import _IDENTITY


_TABLES_PART_9 = (
    {
        "name": "desk_parents",
        "columns": (
            ("id", _IDENTITY),
            ("desk_name", "TEXT NOT NULL"),
            ("parent_surface", "TEXT NOT NULL REFERENCES surfaces(key)"),
            ("standing", "TEXT NOT NULL"),
            ("stated_at", "TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()"),
            ("source", "TEXT NOT NULL"),
            ("source_key", "TEXT NOT NULL UNIQUE"),
        ),
        "constraints": (
            "CHECK (standing IN ('stated', 'withdrawn'))",
        ),
        "twin": False,
    },
    {
        "name": "desk_parent_modes",
        "columns": (
            ("id", _IDENTITY),
            ("parent_surface", "TEXT NOT NULL REFERENCES surfaces(key)"),
            ("mode", "TEXT NOT NULL"),
            ("stated_at", "TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()"),
            ("source", "TEXT NOT NULL"),
            ("source_key", "TEXT NOT NULL UNIQUE"),
        ),
        "constraints": (
            "CHECK (mode IN ('opt-in', 'automatic'))",
        ),
        "twin": False,
    },
    {
        "name": "desk_opt_ins",
        "columns": (
            ("id", _IDENTITY),
            ("desk_name", "TEXT NOT NULL"),
            ("standing", "TEXT NOT NULL"),
            ("stated_at", "TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()"),
            ("source", "TEXT NOT NULL"),
            ("source_key", "TEXT NOT NULL UNIQUE"),
        ),
        "constraints": (
            "CHECK (standing IN ('opted-in', 'withdrawn'))",
        ),
        "twin": False,
    },
    {
        "name": "desk_exclusions",
        "columns": (
            ("id", _IDENTITY),
            ("desk_name", "TEXT NOT NULL"),
            ("standing", "TEXT NOT NULL"),
            ("reason", "TEXT NOT NULL DEFAULT ''"),
            ("stated_at", "TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()"),
            ("source", "TEXT NOT NULL"),
            ("source_key", "TEXT NOT NULL UNIQUE"),
        ),
        "constraints": (
            "CHECK (standing IN ('excluded', 'lifted'))",
        ),
        "twin": False,
    },
    {
        "name": "identity_assets",
        "columns": (
            ("id", _IDENTITY),
            ("subject_key", "TEXT NOT NULL REFERENCES surfaces(key)"),
            ("kind", "TEXT NOT NULL"),
            ("media_type", "TEXT NOT NULL"),
            ("body", "BYTEA NOT NULL"),
            ("source", "TEXT NOT NULL"),
            ("digest", "TEXT NOT NULL"),
            ("fetched_at", "TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()"),
        ),
        "constraints": (
            "CHECK (kind IN ('vendor-mark', 'github-avatar'))",
            "CHECK (digest ~ '^[0-9a-f]{64}$')",
        ),
        "twin": False,
    },
)
