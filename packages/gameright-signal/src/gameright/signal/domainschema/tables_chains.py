"""The chain record's tables (GR #2575)."""
from __future__ import annotations
from .vocabulary import _IDENTITY, _PERIOD


_TABLES_PART_7 = (
    {
        # A chain (GR #2575): a course of work that
        # outlives the chat that composed it, stood in
        # the store as an authored record — the
        # composition is authored data, in the
        # assignment record's grain, not derived from
        # the board the way a grouping is: no upstream
        # record carries a chain's order, so the act
        # that composes the chain is its source. The
        # row carries the composition's frame only —
        # its stated name, the authoring desk (named
        # by its repository, the house's rule), the
        # done condition in the composer's words, and
        # the record the composition stands from. No
        # state stands on the row: what the chain has
        # come to is derived in the read layer from
        # the legs' own records, never authored here.
        # The twin stands: a chain grows by amendment,
        # and an amendment's prior version is a record,
        # not an overwrite without a past.
        "name": "chains",
        "columns": (
            ("id", _IDENTITY),
            ("name", "TEXT NOT NULL UNIQUE"),
            ("desk", "TEXT NOT NULL"),
            ("done_condition", "TEXT NOT NULL"),
            ("source_ref", "TEXT NOT NULL DEFAULT ''"),
            ("authored_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (),
        "twin": True,
    },
    {
        # One leg of a chain: its place in the stated
        # order, its stated name (the composing
        # record's own — "leg 0", "leg 3's push", or a
        # course's name where no number stands), what
        # it is in one line, and its refs — the leg's
        # own records, each {kind, repo, number},
        # resolvable against the layer's issues and
        # pull_requests. The refs are the only ground
        # the leg's derived state reads; no state
        # stands on the row. The twin stands, as the
        # chain's does: legs are amended as a chain
        # grows.
        "name": "chain_legs",
        "columns": (
            ("id", _IDENTITY),
            ("chain_id", "BIGINT NOT NULL REFERENCES chains(id)"),
            ("position", "BIGINT NOT NULL"),
            ("name", "TEXT NOT NULL"),
            ("subject", "TEXT NOT NULL DEFAULT ''"),
            ("refs", "JSONB NOT NULL DEFAULT '[]'::jsonb"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "UNIQUE (chain_id, position)",
            "CHECK (jsonb_typeof(refs) = 'array')",
        ),
        "twin": True,
    },
    {
        # One joint of a chain: a record standing
        # between two legs, named by their positions —
        # not only between neighbours, since a proof
        # joint reaches across the legs it judges.
        # Its kind is the closed set the design
        # states; its carries is what passes, in one
        # line — the ruling, the context route, the
        # condition. Until this table stood, a chain's
        # joints lived in the composing chat's prose
        # and were restated at every growth; here the
        # joint the composer states is the joint every
        # later surface reads. The twin stands, as
        # the chain's does.
        "name": "chain_joints",
        "columns": (
            ("id", _IDENTITY),
            ("chain_id", "BIGINT NOT NULL REFERENCES chains(id)"),
            ("from_position", "BIGINT NOT NULL"),
            ("to_position", "BIGINT NOT NULL"),
            ("kind", "TEXT NOT NULL"),
            ("carries", "TEXT NOT NULL DEFAULT ''"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "CHECK (kind IN ('sequence', 'succession',"
            " 'run-out', 'absorption', 'waits-on',"
            " 'feeds', 'proof'))",
            "CHECK (from_position <> to_position)",
        ),
        "twin": True,
    },
)
