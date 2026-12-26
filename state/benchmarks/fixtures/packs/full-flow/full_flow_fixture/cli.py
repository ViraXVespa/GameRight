from __future__ import annotations
import sys
from pathlib import Path
from .build import build
from .verify import verify


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        from . import __doc__ as _doc
        print(_doc)
        return 2
    target = Path(argv[0])
    build(target)
    print(f"built the full-flow composite fixture at {target}")
    if "--verify" in argv:
        failures = verify(target)
        if failures:
            for failure in failures:
                print(f"FAIL: {failure}")
            return 1
        print("verify: every structural plant holds")
    return 0
