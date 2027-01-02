"""The livestream periods' own table (GR #3212)."""
from __future__ import annotations
from .vocabulary import _IDENTITY


_TABLES_PART_10 = (
    {
        # The livestream periods (GR #3212, design
        # statement 118 as adopted under GR #3030,
        # verdicted by the SQL Design desk on GR
        # #3213): the record the livestream mode
        # stands on — one row per period the mode
        # stood on, appended by the activation and
        # completed by the close, never rewritten
        # beyond it and never deleted. started_at is
        # stamped by the opening write; ended_at
        # stands NULL while the period stands open
        # and is stamped by the closing write — a
        # close is a stamp on the open row, never a
        # delete. The route that set the period
        # stands as its name, as data: no typed
        # reference (no activation-route registry
        # stands for a foreign key to point at) and
        # no closed CHECK (the Author's routes are
        # hers to extend — GR #3027's channel
        # discipline in this schema). At most one
        # period stands open at a moment: the
        # partial unique index over the open rows
        # (migrations' _INDEXES) carries the
        # invariant, so a second activation is a
        # plainly refused write at the index, never
        # two opens for a reader to adjudicate. The
        # table's only write face is the Author's
        # activation route (domainwrite's livestream
        # acts, reached by the signal group's
        # livestream command): no other writer, no
        # page control, no serve-side setter stands.
        # The live read derives the mode from this
        # record at the asking — mode on while a
        # period stands open, the carried direction
        # the events at or after the open period's
        # start — and stores nothing: no mode column
        # stands here or anywhere. Not twinned: the
        # rows are the record itself, the history
        # the replay read (GR #3216) reads.
        "name": "livestream_periods",
        "columns": (
            ("id", _IDENTITY),
            ("started_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("ended_at", "TIMESTAMPTZ"),
            ("route", "TEXT NOT NULL"),
        ),
        "constraints": (),
        "twin": False,
    },
)
