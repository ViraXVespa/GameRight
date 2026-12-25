"""The claim command's claim act (issue #681), and
the :class:`Act` both acts stand on.

An :class:`Act` carries one act's target and run
state. The claim act: guard on the ledger's read
(another agent's live claim refuses; the same agent's
standing claim completes idempotently), derive the
Row (``statusclaimtext``), post the block, ensure the
labels, and verify — the ledger's re-read must show
the claim standing, keyed as derived, with the label
pair beside it, or the run names what it shows
instead. The release act stands in
``statusclaimrelease`` on the same Act.

Every half-act is named with its reason and remedy —
the claim comment standing without one of its labels,
the release standing without its labels' removal —
and a re-run completes it: the standing state is read
first, and no second block is ever posted over one
that stands.
"""
from __future__ import annotations
from .act import Act  # noqa: F401
from .words import (
    PROVENANCE,  # noqa: F401
    live_claims,  # noqa: F401
    scope_words,  # noqa: F401
)
