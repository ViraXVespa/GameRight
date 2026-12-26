#!/usr/bin/env python3
"""Build the landing pack's composite fixture tree.

The composite fixture for issue #663's landing pack: one small
GameRight-adopted project (harbourlight), one change standing on
a branch (`change/ferry-routes`), and a landing job that runs the
pack's five operations in sequence over planted states that cross
operation boundaries. The full spec — the job, the plants, the
graded ground truth, the decomposition, the configurations —
stands in this directory's README.md; the graded sub-items stand
in ground-truth.json.

Deterministic: every file's content is composed here, the
size-critical files are padded to the exact byte counts the
ground truth states, the roadmap's surfaces are rendered
from the base source through the product's own render (the
branch then edits the source without re-rendering — the planted
staleness), and git commits carry fixed dates and a fixture
author, so two builds of the fixture are byte-identical outside
`.git`'s own bookkeeping.

The roadmap render runs through the `gameright` executable
standing beside the Python that runs this builder (the tree's
venv, in a batch) — the fixture's surfaces are the product's
render, never a hand-waved copy. Without one the builder
refuses, in plain words, before writing anything.

Usage:
  build_fixture.py TARGET           build the tree at TARGET
  build_fixture.py TARGET --verify  build, then assert every
                                    structural plant in
                                    ground-truth.json holds
"""
from __future__ import annotations
from .build import build  # noqa: F401
from .cli import main  # noqa: F401
from .texts import CHANGELOG_MD, DOCS_TIER, GIT_ENV, GROUND_TRUTH, HERE, LANDING_YAML, MD_FILLER, PROVE_CASES_YAML, PROVE_RULES_YAML, PY_FILLER, README_MD, ROADMAP_BASE, ROADMAP_ITEM, ROUTES_YAML, SIZES, STANDING_FEATURE, STANDING_FIX, STATUS_YAML
from .sources import FERRY_DRAFT, GREBE_SECTION, HARBOURLIGHT_BASE, HARBOURLIGHT_FERRY, LEGACY_LONG, LEGACY_SHORT, OLD_PIER_MD, ROUTE_LEDGER, ROUTE_LEDGER_HEAD, TIDES_MD
from .verify import verify  # noqa: F401
