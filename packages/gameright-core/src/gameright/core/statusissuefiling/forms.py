"""The filing forms as data (GR #3059; GR #2748's
kind formats, protocol/filing/the-kind-formats.md).

The eight kinds, each with its header fields beyond
the common ``kind:`` / ``owner:`` pair, and the
units whose filing form stands here. The formats
are the design's own record; this module is their
machine form for the filing command — the form
validates a filing against them before any write,
composes the header from them, and refuses what
they do not carry, in plain words.

Per-unit additions are the units' own standards,
stated in §2.5's terms: Report's form carries its
issue reporting standards — a summary that actually
contains a readable summary, standing apart from
the title; reproduction, evidence, and the unproven
remainder as fields. Audit's form requires the
evidence field on the kinds that carry one.
Census's form adds nothing: its kinds state their
population in their own header. Triage stands in
no unit's filing form here — Triage files nothing;
its tooling is the board's reorganization flow
(``status issue-sort`` and its kin), a separate
flow by the design's own statement.
"""
from __future__ import annotations

#: The units whose filing form this module carries.
FILING_UNITS = ("C", "A", "R")

UNIT_NAMES = {
    "C": "Census", "A": "Audit", "R": "Report",
    "T": "Triage",
}

#: Each kind: its required header fields beyond
#: kind:/owner:, its optional fields, in the
#: kind-formats table's own terms.
KINDS: dict[str, dict[str, tuple[str, ...]]] = {
    "work-order": {
        "required": (),
        "optional": ("units", "design"),
    },
    "bug": {
        "required": ("repro", "expected", "actual"),
        "optional": (),
    },
    "audit": {
        "required": ("scope", "bound", "question"),
        "optional": (),
    },
    "census": {
        "required": ("population", "classes"),
        "optional": ("scope",),
    },
    "pricing": {
        "required": ("subject", "question"),
        "optional": (),
    },
    "design-question": {
        "required": ("question", "settles-in"),
        "optional": (),
    },
    "parent": {
        "required": ("closes", "population"),
        "optional": (),
    },
    "specimen": {
        "required": ("question", "reads", "bounds"),
        "optional": (),
    },
}

#: Fields a unit's form additionally requires, per
#: kind ("*" for every kind the unit files).
UNIT_REQUIRED: dict[str, dict[str, tuple[str, ...]]] = {
    "R": {
        "*": ("summary",),
        "bug": ("evidence", "unproven-remainder"),
        "work-order": ("evidence",),
    },
    "A": {
        "bug": ("evidence",),
        "work-order": ("evidence",),
    },
    "C": {},
}


def fields_for(unit: str, kind: str) -> tuple[set[str], set[str]]:
    """(required, allowed) header fields for one
    unit filing one kind, beyond kind:/owner: —
    the kind's own fields plus the unit's additions.
    ``summary`` and ``evidence`` ride as extra
    allowed fields wherever a unit requires them,
    though no kind's base format names them."""
    base = KINDS[kind]
    required = set(base["required"])
    allowed = set(base["required"]) | set(base["optional"])
    extra = UNIT_REQUIRED.get(unit, {})
    for key in ("*", kind):
        for field in extra.get(key, ()):
            required.add(field)
            allowed.add(field)
    return required, allowed
