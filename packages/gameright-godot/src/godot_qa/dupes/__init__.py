"""Duplicate-code finder: function clones, line-block clones, and literal-blind repeats.

Extracted from the demo's `tools/lib/lint/` dupes files
(list_dupes.py and its helpers there); the detection semantics are the demo's, unchanged.
Kinds, ranked by score (copies-1)*lines:

  exact   function bodies identical after comments/blank lines are dropped (name ignored)
  shape   same control flow once params and locals are renamed
  near    same shape once string and number literals are masked too
  block   >= min_block consecutive code lines repeated verbatim in 2+ places
          (not inside an already reported function)
  nblock  the same, with string/number literals masked
  run     >= min_run adjacent calls in one file that differ only in literals or signs
  clone   >= min_clone lines repeated in one file or across files once literals,
          signs and local names are masked

Scan scope: gd = every .gd under the configured live dirs (the demo's
gd_lib.LIVE_GD_DIRS: scripts/ and tools/data/), py = every .py under
tools/. Both are DupesConfig fields; a project with a different layout
passes its own.
"""
from __future__ import annotations
from .config import (
    DEFAULT_CONFIG,  # noqa: F401
    DEFAULT_GATE_SCORE,  # noqa: F401
    DEFAULT_MIN_BLOCK,  # noqa: F401
    DEFAULT_MIN_CLONE,  # noqa: F401
    DEFAULT_MIN_LINES,  # noqa: F401
    DEFAULT_MIN_RUN,  # noqa: F401
    DupesConfig,  # noqa: F401
    SKIP,  # noqa: F401
)
from .groups import (
    block_groups,  # noqa: F401
    build,  # noqa: F401
    collect,  # noqa: F401
    drop_inside_funcs,  # noqa: F401
    find,  # noqa: F401
    func_groups,  # noqa: F401
    run,  # noqa: F401
)
from .normalize import (
    HEADER,  # noqa: F401
    IDENT,  # noqa: F401
    KINDS,  # noqa: F401
    LOCAL,  # noqa: F401
    NUM,  # noqa: F401
    Norm,  # noqa: F401
    STR,  # noqa: F401
    TRIVIAL,  # noqa: F401
    code_lines,  # noqa: F401
    func_starts,  # noqa: F401
    gd_exact,  # noqa: F401
    gd_funcs,  # noqa: F401
    gd_shape,  # noqa: F401
    mask,  # noqa: F401
    py_funcs,  # noqa: F401
    strip_comment,  # noqa: F401
)
