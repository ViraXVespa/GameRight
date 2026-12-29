"""suiteshardchild — the shard's modules form, with
per-module times.

``suiterun``'s modules form ran its grandchild as
``python -m unittest <modules>``: one process, one
aggregate ``Ran N tests in Ts`` line, and no per-module
record — so the board re-earn (issue #2130) could price a
shard only as a pile, and the membership form (issue
#2520) could carry that price no further than the pile's
members share it, uniformly. The godot pair's deals read
the cost: priced balanced to the unit, their shards ran
at ratios no pile correction could see, because a pile's
total cannot price its members (issue #2539).

This child is that grandchild with the record the
pricing needs. It loads the named modules and runs them
under unittest's own ``TextTestRunner`` — the same
loader, the same runner, the same printed grammar
(``python -m unittest`` is this with a plainer result
class) — with a result class that accumulates each
module's seconds by its test classes' module, the local
timing form's attribution (``suiteshardemit.emit_weights``).
After the run it prints one line per module the run
attributed time to, in the membership line's family:

    Shard module seconds: <module> <seconds>

and exits 0 only when the run succeeded, exactly as the
form it replaces. The lines stand in the shard's text,
where the board re-earn's seconds form reads them per
shard (the membership lines segment the group). A module
whose cases live in a sibling's classes attributes its
time to the sibling, as the timing form's does; the
re-earn prices only the modules a shard's membership
names, so an outsider's line stands in the record
unpriced, and the module it fed keeps its prior price.
"""
from __future__ import annotations

import sys
import time
import unittest
import warnings


class _ModuleTimingResult(unittest.TextTestResult):
    """TextTestResult accumulating per-module seconds,
    each test's span charged to its class's module."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.module_seconds: dict[str, float] = {}
        self._mark = 0.0

    def startTest(self, test) -> None:  # noqa: N802
        super().startTest(test)
        self._mark = time.perf_counter()

    def stopTest(self, test) -> None:  # noqa: N802
        super().stopTest(test)
        module = test.__class__.__module__
        self.module_seconds[module] = (
            self.module_seconds.get(module, 0.0)
            + (time.perf_counter() - self._mark))


def main(argv: list[str] | None = None) -> int:
    names = list(sys.argv[1:] if argv is None else argv)
    # python -m unittest judges with the default warning
    # filters standing (unittest.main applies them when
    # the interpreter carries none of its own); this form
    # judges the same way.
    if not sys.warnoptions:
        warnings.filterwarnings("default")
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for name in names:
        suite.addTests(loader.loadTestsFromName(name))
    runner = unittest.TextTestRunner(
        verbosity=1, resultclass=_ModuleTimingResult)
    result = runner.run(suite)
    for module in sorted(result.module_seconds):
        sys.stderr.write(
            f"Shard module seconds: {module} "
            f"{result.module_seconds[module]:.1f}\n")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
