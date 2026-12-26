"""The output store: whole bodies behind the short-output surface.

The contract (``contract.py``) keeps every command's stdout inside
a hard budget; what did not fit was the caller's loss — written to
one overflow file when the CLI ran the command, truncated away
entirely on the MCP door. The store is the long tail's home behind
that surface (issue #744; the shape is Atlas ADE's q store, studied
as prior art — the thanks stands in docs/credits.md):

- A command whose body exceeds the budget stores the body whole
  here and serves in its place the body's head, its stated
  verdict lines and its tail, plus a handle (``q17``) naming the
  stored body. ``gameright look output`` pages or searches it.
- The verdict lines are selected on the producing command's own
  verdict vocabulary — the contract's three statuses (PASS, FAIL,
  INFO) carried as whole words, and the RESULT lines a nested run
  left in the body — never on an English error-word regex fitted
  to one engine's habits.
- The store is a cache: it lives under ``_logs/``, may be deleted
  whole at any time, and is never the source of a fact. A handle
  whose entry is gone (pruned, deleted) reads as a plain-words
  INFO; the remedy is re-running the command.
- Retention is by count and by total size, oldest first — never
  by wall-clock age alone: at most MAX_ENTRIES bodies and
  MAX_TOTAL_BYTES across the store, and the newest body always
  stands, even when it alone exceeds the size budget.
"""
from __future__ import annotations
from .build_output import (
    build_output,  # noqa: F401
    output,  # noqa: F401
)
from .store_dirname import (
    INDEX_NAME,  # noqa: F401
    MAX_ENTRIES,  # noqa: F401
    MAX_TOTAL_BYTES,  # noqa: F401
    OutputStore,  # noqa: F401
    STORE_DIRNAME,  # noqa: F401
    VERDICT_LIMIT,  # noqa: F401
    count_verdict_lines,  # noqa: F401
    store_dir,  # noqa: F401
    verdict_lines,  # noqa: F401
)
