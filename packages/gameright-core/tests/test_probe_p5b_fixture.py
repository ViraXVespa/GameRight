"""Probe P5b fixture, re-run against the cured layer
(GR #2593, closing run 8 of issue #2584):
this test fails on purpose, in the suite's own
unittest form — the first staging's bare-function
form collected zero tests and its green head
landed, a collision recorded on the card. The
probe stages a settled failing twin — the CI
tests job's run over this head — under a newer
cancelled run of the same name, and reads
pr-verify's two forms against the pair. The
file stands only on the probe branch; the
branch is red from its first head, so no
landing can take it."""
from __future__ import annotations

import unittest


class P5bFixtureTest(unittest.TestCase):
    def test_p5b_fixture_fails_by_design(self) -> None:
        raise AssertionError(
            "P5b fixture: this failure is the injection "
            "(issues #2584, #2593) — the failing twin, by design"
        )


if __name__ == "__main__":
    unittest.main()
