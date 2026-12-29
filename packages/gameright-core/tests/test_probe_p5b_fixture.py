"""Probe P5b fixture (issue #2584): this test
fails on purpose. The probe stages a settled
failing twin — the CI tests job's run over this
head — under a newer cancelled run of the same
name, and reads pr-verify's two forms against
the pair. The file stands only on the probe
branch; it never lands."""
from __future__ import annotations


def test_p5b_fixture_fails_by_design() -> None:
    raise AssertionError(
        "P5b fixture: this failure is the injection "
        "(issue #2584) — the failing twin, by design"
    )
