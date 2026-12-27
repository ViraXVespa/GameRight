"""conditional-deps (issue #2121): the declared conditional
dependency sets — judged in prove, exercised in the tests CI.

Two halves over one shared read of the declarations:

  * the prove half (check.conditional_deps_check): every
    conditional import in the product carries a declared
    dep, judged statically as a conformance check;
  * the tests half (exercise.exercise_conditional_deps):
    each declared set actually installed and loaded in an
    isolated venv — its deps and the components under it
    importing, its gated suites running — so a missing or
    broken conditional dep fails as a test result.
"""
from __future__ import annotations

from .check import conditional_deps_check  # noqa: F401
from .exercise import exercise_conditional_deps  # noqa: F401
