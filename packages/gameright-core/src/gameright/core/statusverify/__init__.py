"""Verification-evidence records: what main may
accept as "verified" (incorporation slice 4,
issue #526; design §2.3).

A desk claim that moves the map — *verified, live,
passing, drained, landed* — used to be accepted on
the claim's own say-so, and the day's record shows
the species it produced: verifications that read a
flag, a boolean, a counter, and presented themselves
as rendered-state witnesses. The evidence block is
the record that answers it. A map-moving claim, in
the channels the check reads (the receipts channel
and the checkpoint — the two places claims land in
writing), carries on its face:

- ``substrate:`` — what was actually read: the URL,
  the build stamp or commit sha, the checkout and
  its state, the API and query — the identity of
  the thing read, per R4;
- ``evidence:`` — the kind: ``rendered`` (a
  rendered-state read — a capture, a served page's
  payload, a live API response) or ``flag`` (a
  boolean, a status field, a counter) — named as
  which it is;
- ``provenance:`` — the read and its instant, per
  R1: who read it, and when.

``status verify-check`` reads the named claims
sources and judges every map-moving claim in them:

- a claim carrying no evidence block at all is
  **unrecorded** — the defect is main's acceptance
  of it, named on the record;
- a claim carrying part of a block, or an evidence
  kind outside the vocabulary, is **malformed**;
- a claim whose substrate this machine can re-read
  (a GitHub issue, pull, or comment URL, or a file
  in the tree — the forms the dispatch records'
  citations already take) is **re-read in this
  run**, and a ``figure:`` the record asserts is
  compared where the substrate yields that figure's
  kind: an issue or pull substrate yields its state
  (open / closed / merged), and a figure that
  disagrees is a **disagrees** defect. A figure of
  any other kind is named not-compared on the
  claim's line — the re-read still resolves the
  substrate, and no comparison is invented;
- a substrate that cannot be read, or a provenance
  carrying no instant, leaves the claim
  **unresolved**; a substrate in no form this
  machine can re-read leaves it **unreached** —
  the design's honest remainder (§3.3): the block
  can be required and its kind labelled, but where
  the substrate is a state only a human walk
  reaches, the truth of the read rests on the
  reader. Both classes leave the run **unverified**
  — never a pass over a claim the check did not
  reach;
- a claim resting on a **flag** read, over a
  substrate a rendered read can reach, is **weak**:
  accepted, never refused, and labelled the weaker
  kind on the record — permanently. The label is
  derived from the record's own declared kind on
  every run, so no later run can present the claim
  at full strength while the record stands on a
  flag read; the claim is upgraded only by being
  re-made on a rendered read, as a new record.

The section's state is ``defective`` when any
claim is unrecorded, malformed, or disagrees;
``unverified`` when any claim is unresolved or
unreached, or a source cannot be read; ``weakened``
when every claim stands recorded and resolved but
at least one is weak; and ``sound`` otherwise. The
run passes on sound and weakened — a weak claim is
labelled, not refused — and fails on any other
state. A set of sources carrying no map-moving
claim at all is **unverified**, never a pass: the
check does not certify an empty universe (the
family's no-vacuous-pass rule). The named sources
are the window: each receipts batch is one send's
worth of claims, and the checkpoint is the current
claims surface — the check takes no --since, and
says so rather than pretending a finer window.

The claims sources resolve in order: ``--claims
PATH`` (repeatable; the config is not loaded at
all, the gates-check rule) → the ``claims:`` path
list in design/status.yaml (layered top-level /
profile exactly like ``gates:``) → the configured
checkpoint file, the design's named default input.
Nothing named anywhere is a plain-words refusal —
no run, no verdict over sources the check was
never pointed at.

Records are written for claims as they are made,
going forward: the check papering nothing over old
claims — an old claim without a block is named
unrecorded, not quietly supplied one.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status verify-check`` is a **read** — it reads
the claims sources and the substrates they name,
and writes nothing.
"""
from __future__ import annotations
from .check import (
    CHECK_PROVENANCE,  # noqa: F401
    compute_section,  # noqa: F401
    section_lines,  # noqa: F401
)
from .handler import (
    run_verify_check,  # noqa: F401
    verify_check,  # noqa: F401
)
from .judge import judge_claim  # noqa: F401
from .parse import (
    MAP_MOVING,  # noqa: F401
    parse_block,  # noqa: F401
    parse_claims,  # noqa: F401
    split_units,  # noqa: F401
)
