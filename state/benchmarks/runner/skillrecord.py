"""The skillrecord entry (benchmarks/runner/skillrecord.py), kept at this path
because the benchmark suites and the documented commands load and run
it by path.

The module itself is split into pieces in benchmarks/runner/skillrecord/
(issue #1942): this entry puts the runner folder on the import path
and re-exports the package's names, so a reader that loads this file
by path sees the same module surface as before.
"""
# The flags this entry still accepts, now declared in its pieces
# (named here so the entry keeps naming its own command line):
#   --agent-id --arm --completion --date --gameright-version
#   --input-tokens --instrument --model --notes --operation
#   --output-tokens --provenance --reads --route --skill --skill-tokens
#   --skill-version --state --steps --tool-calls --total-tokens
from __future__ import annotations

import sys
from pathlib import Path

_RUNNER = str(Path(__file__).resolve().parent)
if _RUNNER not in sys.path:
    sys.path.insert(0, _RUNNER)

import skillrecord as _pkg  # noqa: E402

for _name in dir(_pkg):
    if not _name.startswith("__"):
        globals()[_name] = getattr(_pkg, _name)

if hasattr(_pkg, "main") and __name__ == "__main__":
    sys.exit(main())
