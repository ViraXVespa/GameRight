#!/usr/bin/env python3
"""Build the full-flow pack's composite fixture tree.

The composite fixture for issue #663's full-flow pack: one
small GameRight-adopted project (waymark, a harbour
waymarking toolkit) carrying a declared flow, and one job
that runs the whole cycle over it — gather, understand,
implement, prove, then the landing pack's four operations
at the finish. The full spec — the job, the plants, the
graded ground truth, the decomposition, the configurations
— stands in this directory's README.md; the graded
sub-items stand in ground-truth.json.

Deterministic: every file's content is composed here, the
size-critical sources are padded to the exact byte counts
the ground truth states, and the git history is the
adopted base on `main` with the job's branch
(`gale-warning`) standing checked out at the same commit —
the job makes the branch's commits. Two builds of the
fixture are byte-identical outside `.git`'s own
bookkeeping.

The builder refuses to overwrite a standing tree, and
refuses to run without the tree's own `gameright` beside
its Python — the fixture's states are the product's to
judge, so the build stands under the product's install or
not at all.

Usage:
  build_fixture.py TARGET           build the tree at TARGET
  build_fixture.py TARGET --verify  build, then assert every
                                    structural plant in
                                    ground-truth.json holds
"""
from __future__ import annotations
from .build import build  # noqa: F401
from .cli import main  # noqa: F401
from .texts import (
    CHANGELOG_MD,  # noqa: F401
    CHARTCHECK_PY,  # noqa: F401
    CHARTS_PY,  # noqa: F401
    CODE_MAP_MD,  # noqa: F401
    FLOW_YAML,  # noqa: F401
    GIT_ENV,  # noqa: F401
    GROUND_TRUTH,  # noqa: F401
    HERE,  # noqa: F401
    LANDING_YAML,  # noqa: F401
    PROVE_CASES_YAML,  # noqa: F401
    PY_FILLER,  # noqa: F401
    README_MD,  # noqa: F401
    ROUTES_YAML,  # noqa: F401
    SAILS_PY,  # noqa: F401
    SIGNALCHECK_PY,  # noqa: F401
    SIGNALS_PY,  # noqa: F401
    SIZES,  # noqa: F401
    STANDING_FIX,  # noqa: F401
    STATUS_YAML,  # noqa: F401
)
from .verify import verify  # noqa: F401
