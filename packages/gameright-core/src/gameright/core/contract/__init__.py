"""The tool-contract kit: how every gameright command talks to its caller.

The contract, carried over from the demo's tools and kept deliberately small:

- Body output stays inside a hard budget (lines and bytes). Overflow is not
  printed; the full body goes to the output store (``outputstore/``)
  when the dispatch attached one — the caller is served the head, the
  stated verdict lines and the tail, plus a handle to page the
  whole — or to an overflow file when only a path was given, and one
  note line names what was kept where.
- The last line of stdout is always one machine-readable result line:
  ``RESULT <PASS|FAIL|INFO> k=v ...``
- Exit codes: 0 = ok (PASS or INFO), 1 = findings (FAIL), 2 = usage error
  (argparse already exits 2 on bad arguments; handlers never return it).

This module lives in gameright-core: it depends on nothing in the
rest of the tools and knows nothing about any game.
"""
from __future__ import annotations
from .reporter import (
    Reporter,  # noqa: F401
    run,  # noqa: F401
)
from .result import (
    DEFAULT_MAX_BYTES,  # noqa: F401
    DEFAULT_MAX_LINES,  # noqa: F401
    WHOLE_BODY_COMMANDS,  # noqa: F401
    WHOLE_BODY_MAX_BYTES,  # noqa: F401
    WHOLE_BODY_MAX_LINES,  # noqa: F401
    EXIT_FINDINGS,  # noqa: F401
    EXIT_OK,  # noqa: F401
    EXIT_USAGE,  # noqa: F401
    STATUSES,  # noqa: F401
    exit_for,  # noqa: F401
    format_result,  # noqa: F401
)
