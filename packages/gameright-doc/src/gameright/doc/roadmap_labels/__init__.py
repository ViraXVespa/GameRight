"""The label layer of ``gameright doc roadmap`` (#465).

The board derivation (#260) reads a cited item's progress off
its issues' open/closed states. DepthDriver's issue organization
adds a second, orthogonal read: the taxonomy labels the issues
themselves carry — the agreement families ``desk:<name>`` (who
owns the work; the label is the SOURCE of ownership, rendered
never derived) and ``state:<name>`` (buildable / gated /
in-flight / standing), plus the resource family
``needs:<name>`` (below). The area axis is NOT a label family
any more: ``lane:`` retired under Vira's adoption ruling
(2026-12-13) in favour of the derived row (see
``roadmap_rows``), and this module does not read it. This
module is the pure half of the label read: given one item's
cited issues' label sets, its board-derived state and its
``needs:`` field, it computes the item's labels, its resource
markers, its triage state and the reconciliation lines the
drift read reports. It does no I/O and imports nothing from
the roadmap module, so the rules can be tested — and read —
on their own.

**Resource markers.** The ``needs:`` LABEL family on issues
(today only ``needs:gpu``) is a different object from the
item's ``needs:`` FIELD in the roadmap source (which names
the item's gate): the field lives in the yaml, the labels
live on GitHub, and the two share only the word — code and
docs keep them apart by always saying which is meant.
Resource families do not follow the agreement rule: a marker
is a UNION over the item's cited issues — if any part of the
work needs the GPU, the item's work queues on the GPU — so
there is no dispute and no missing-family report for them;
partial marking is not a conflict.

**Agreement.** A family speaks for an item when the cited issues
that carry the family agree on one value; that value is the
item's. Cited issues that carry two different values make the
family DISPUTED: the item carries no value for it, and the
disagreement is reported — never silently resolved by picking
one. A cited issue that lacks a family its siblings carry does
not block the agreement; the gap is reported by the drift read
instead (a partially labelled citation is a labelling debt, not
a contradiction).

**Precedence — the display (triage) state of a cited item.**
First match wins, and the order is deliberate:

1. **done** — every cited issue closed. The board outranks
   every label: work that has finished is finished, and a
   ``state:`` label still standing on it is drift (the gate
   label outlived the work), reported by the drift read.
2. **gated** — the agreed ``state:`` is ``gated``. The gate
   outranks the open-board states below it: a gated item whose
   issues all stand open is gated, not merely planned. The
   gate is named by the item's ``needs:``.
3. **standing** — the agreed ``state:`` is ``standing``:
   ongoing work that does not march toward done.
4. **in-progress** — the agreed ``state:`` is ``in-flight``
   (work has started, even if no cited issue has closed yet),
   or the board derives in-progress (some cited issue closed).
5. **buildable** — the agreed ``state:`` is ``buildable``:
   planned, unblocked, ready to pick up.
6. The board's own word — **planned** (or the stored
   ``pending-verification``, which the board never derives).

Only the triage/display word follows this precedence. The
item's progress state — the one counts, percentages and the
badge stand on — still derives from the board alone (#260),
so the status packet's mirrored reader and this module cannot
disagree about progress.
"""
from __future__ import annotations
from .families import (
    FAMILIES,  # noqa: F401
    ItemLabels,  # noqa: F401
    RESOURCE_FAMILIES,  # noqa: F401
    STATE_BUILDABLE,  # noqa: F401
    STATE_GATED,  # noqa: F401
    STATE_IN_FLIGHT,  # noqa: F401
    STATE_STANDING,  # noqa: F401
    TRIAGE_STATE_ORDER,  # noqa: F401
    family_values,  # noqa: F401
    item_labels,  # noqa: F401
    taxonomy_labels,  # noqa: F401
    triage_state,  # noqa: F401
)
from .reconcile import reconciliation_lines  # noqa: F401
