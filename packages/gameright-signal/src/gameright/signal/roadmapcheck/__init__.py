"""The roadmap-currency check (issue #1293): each consumer
board's roadmap read against its live open set, on the board
reconciler's cycle, in the triage flags' own form.

GR #1277 cured GameRight's roadmap by hand and GR #1276 cured
the reader, but the read itself was never a carried capability
— DepthDriver's and the game tree's roadmaps each needed a
hand commission the same night (the Author's correction,
2026-12-18: "Fixing GameRight should have made those ones fix
themselves automatically."). This module is the read carried:
a pure divergence computation over the cured reader's per-item
derivation (``gameright.core.statuspacket.roadmap_item_states``
— the packet mirror's own derivation, so the check names the
divergences the packet would name, never a second opinion),
and an emission in the flags' standing form (``flagemit.py``):
one journal event per flag episode under the family's kind
``triage.flagged``, latched through the sustained-condition
primitive, routed to the board's owning desk and the
orchestrator. It flags; the owning desks re-cut, as with the
grouping flags. Nothing here posts to a face or edits a
roadmap.

The divergence classes, stated by form (the family's
hyphenated vocabulary, beside ``grouping-no-milestone`` and
its kin):

- ``roadmap-uncited`` — open work uncited: an open issue the
  board's roadmap does not cite, by the ``issue:`` field or
  an "also cites" prose clause (the reader's citation set,
  whole).
- ``roadmap-cited-done`` — an item whose cited work stands
  closed (the board derives ``done``) while the item's stored
  status stands open.
- ``roadmap-cited-stale`` — an item whose stored status the
  board's live derivation contradicts in any other direction:
  a stored ``done`` over cited work that stands open, a stored
  ``planned`` over work already partly closed, and their kin.

The ahead discipline binds the check as it binds the reader:
an item standing ahead of the board on its ``ahead:`` stated
evidence is never flagged in either cited class — the source
and the board do not disagree there; the source declares a
standing lead. And the derivation degrades whole, as the
reader's does: a board whose read is not live (no board read
behind it, or a cited issue the read cannot cover) raises no
flags at all — the caller names the board's pass refused in
the cycle record instead of flagging from stored states.
"""
from __future__ import annotations
from .emission import (
    RoadmapEmission,  # noqa: F401
    emit_roadmap_flags,  # noqa: F401
)
from .flags import (
    FORM_CITED_DONE,  # noqa: F401
    FORM_CITED_STALE,  # noqa: F401
    FORM_UNCITED,  # noqa: F401
    INGRESS,  # noqa: F401
    KIND,  # noqa: F401
    ROADMAP_FORMS,  # noqa: F401
    RoadmapFlag,  # noqa: F401
    roadmap_flags,  # noqa: F401
)
