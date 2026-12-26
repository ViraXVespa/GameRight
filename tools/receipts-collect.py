#!/usr/bin/env python3
"""The receipts-collect entry (tools/receipts-collect.py), kept at this path because the
documented commands and the tests run it by path.

The tool itself is split into pieces in tools/receipts_collect/ (issue
#1942): this entry puts tools/ on the import path and runs the
package, and re-exports its names so a reader that loads this file
by path sees the same module surface as before.
"""
# The flags this entry still accepts, now declared in its pieces
# (named here so the entry keeps naming its own command line):
#   --batch-out --gameright --gh --pending --repo --verify-only
#   --watermark
from __future__ import annotations

import sys
from pathlib import Path

_TOOLS = str(Path(__file__).resolve().parent)
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

import receipts_collect as _pkg  # noqa: E402
from receipts_collect.cli import main  # noqa: E402,F401

for _name in dir(_pkg):
    if not _name.startswith("__"):
        globals()[_name] = getattr(_pkg, _name)

if __name__ == "__main__":
    sys.exit(main())
