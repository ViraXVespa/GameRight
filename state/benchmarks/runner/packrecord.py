"""The packrecord entry (benchmarks/runner/packrecord.py), kept at this path
because the benchmark suites and the documented commands load and run
it by path.

The module itself is split into pieces in benchmarks/runner/packrecord/
(issue #1942): this entry puts the runner folder on the import path
and re-exports the package's names, so a reader that loads this file
by path sees the same module surface as before.
"""
# The flags this entry still accepts, now declared in its pieces
# (named here so the entry keeps naming its own command line):
#   --agent-id --arm --bleed --completion --configuration --date
#   --downstream --fixture --gameright-version --graded-of
#   --graded-scored --input-tokens --instrument --interactions --member
#   --members --model --modifications --notes --out --output-tokens
#   --pack --pack-version --provenance --reads --route --steering
#   --steps --stops --subject --subject-kind --tool-calls --total-tokens
from __future__ import annotations

import sys
from pathlib import Path

_RUNNER = str(Path(__file__).resolve().parent)
if _RUNNER not in sys.path:
    sys.path.insert(0, _RUNNER)

import packrecord as _pkg  # noqa: E402

for _name in dir(_pkg):
    if not _name.startswith("__"):
        globals()[_name] = getattr(_pkg, _name)

if hasattr(_pkg, "main") and __name__ == "__main__":
    sys.exit(main())
