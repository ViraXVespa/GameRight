"""``gameright doc prune``: automatic log pruning — the demo's `clean`, reborn.

Vira's decision (2026-12-07): clean is ported as automatic pruning by
TOTAL SIZE — measure ``_logs/`` as a whole, and when it exceeds the
budget delete the oldest runs first until it fits. The demo's weekly
``--new-week`` ritual (wipe every summary at week start) is gone, as
are its age-based raw-log rules.

Placement (Vira's ruling, 2026-12-07, revising this command's first
landing): prune lives in the DOC group, not look. Look is the
read-only group; doc is the repo's writing group — the home of
``gameright doc patch`` — and a command that deletes belongs with the
writers. It still works on the session/log surface: the run-log
layout parsing (index rows, stamps, the legacy fallback) is shared
with ``gameright look summary`` from ``gameright.core.session``, not duplicated,
and summary remains the read side of the same logs.

Safety is the design centre, because this command deletes:
- The default mode is a dry-run report; deletion needs --apply.
- Nothing outside <root>/_logs/ is ever touched: _logs itself must
  not be a symlink and must resolve inside the root, symlinked files
  are never candidates, and every file is re-checked against its job
  folder before it is unlinked.
- Each job's newest run is always kept, so `gameright look summary` always
  has something to read; legacy summary.txt files are kept too.
- index.txt is never deleted; after a prune it is rewritten keeping
  only the rows whose summary file still exists (comments and blank
  lines preserved), which is exactly the contract the summary
  command's index parsing already tolerates.

The builder is pure (tree in, lines out) like the other builders;
the handler is a thin registry adapter. A missing root or a tree
with no _logs/ degrades to plain-words INFO with exit 0.
"""
from __future__ import annotations
from .build import (
    build_prune,  # noqa: F401
    prune,  # noqa: F401
)
from .runs import (
    DEFAULT_MAX_MB,  # noqa: F401
    MAX_LISTED_FILES,  # noqa: F401
    _logs_total,  # noqa: F401
)
