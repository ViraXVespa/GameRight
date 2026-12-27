"""suiteshardemit — re-earn a suite's shard-weights table.

Split out of ``suiteshard`` at the file cap: a timing discovery
run over the suite, each module's share of the whole scaled to
the suite's declared suite_seconds (its standing measure), the
table written in the form :func:`suiteshard.load_weights` reads,
provenance stated in the file. Modules the timing run never
reached (a file whose cases live in a sibling's classes) take
the median share, as the partition's own default would give
them. Local absolute times are the measuring machine's; the
shares are the datum the partition deals by, and the table is
re-earned from the board's per-shard lines when they stand.
"""
from __future__ import annotations

import json
import statistics
import time
import unittest
from pathlib import Path

from .suiteshard import declared_seconds, package_root, suite_modules


def emit_weights(suite_dir: str, out_path: Path) -> dict[str, float]:
    """Time the suite per module and write its weights table
    to ``out_path``; returns the weights written."""
    suite = unittest.TestLoader().discover(
        suite_dir, top_level_dir=suite_dir)
    durations: dict[str, float] = {}

    class Timing(unittest.TestResult):
        def __init__(self) -> None:
            super().__init__()
            self.mark = 0.0

        def startTest(self, test) -> None:  # noqa: N802
            super().startTest(test)
            self.mark = time.perf_counter()

        def stopTest(self, test) -> None:  # noqa: N802
            super().stopTest(test)
            module = test.__class__.__module__
            durations[module] = durations.get(module, 0.0) + (
                time.perf_counter() - self.mark)

    suite.run(Timing())
    total = sum(durations.values())
    declared = declared_seconds(suite_dir) or total
    weights: dict[str, float] = {}
    if total > 0:
        median_share = statistics.median(
            v / total for v in durations.values())
        for name in suite_modules(suite_dir):
            share = durations.get(name, 0.0) / total or median_share
            weights[name] = max(0.1, round(share * declared, 1))
    table = {
        "suite": package_root(suite_dir).name,
        "source": "Per-file shares of a full-suite timing run "
                  "(gameright.core.suiteshard --emit-weights), "
                  "scaled to the suite's declared suite_seconds.",
        "board_suite_seconds": declared,
        "weights": weights,
    }
    out_path.write_text(json.dumps(table, indent=1) + "\n",
                        encoding="utf-8")
    return weights
