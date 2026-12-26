"""The fixture builder's entry (build_fixture.py), kept at this path
because the fixture READMEs, the benchmark suites and the documented
commands load and run it by path.

The builder itself is split into pieces in build_fixture/ beside it
(issue #1942): this entry runs the package and re-exports its names,
so a reader that loads this file by path sees the same module
surface as before.
"""
from __future__ import annotations

import sys
from pathlib import Path

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import full_flow_fixture as _pkg  # noqa: E402
from full_flow_fixture import __doc__ as _DOC  # noqa: E402

for _name in dir(_pkg):
    if not _name.startswith("__"):
        globals()[_name] = getattr(_pkg, _name)

if __name__ == "__main__":
    sys.exit(main())
