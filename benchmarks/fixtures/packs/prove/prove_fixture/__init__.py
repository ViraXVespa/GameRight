#!/usr/bin/env python3
"""Build the prove pack's composite fixture tree.

The composite fixture for issue #663's prove pack: one small
GameRight-adopted project (gullhaven, a lighthouse keeper's
toolkit) whose prove state stands in need of the repair loop
the pack exists for — triage the standing failures, add the
case the coverage lacks, stand the coverage up to its four
zeros, sweep the docs budget with its dispositions, and
resolve the duplicates the sweep names. The full spec — the
job, the plants, the graded ground truth, the decomposition,
the configurations — stands in this directory's README.md;
the graded sub-items stand in ground-truth.json.

Deterministic: every file's content is composed here, the
size-critical docs are padded to the exact byte counts the
ground truth states (the one size the job's cut must
cross — the logbook page — is composed of stated
content alone, no padding, so the faithful cut crosses the
tier on content), and the git history is a single commit
with fixed dates and a fixture author, so two builds of the
fixture are byte-identical outside `.git`'s own bookkeeping.

The builder refuses to overwrite a standing tree, and
refuses to run without the tree's own `gameright` beside its
Python — the fixture's states are the product's to judge, so
the build stands under the product's install or not at all.

Usage:
  build_fixture.py TARGET           build the tree at TARGET
  build_fixture.py TARGET --verify  build, then assert every
                                    structural plant in
                                    ground-truth.json holds
"""
from __future__ import annotations
from .build import build  # noqa: F401
from .cli import main  # noqa: F401
from .texts import CODE_MAP_MD, DOCS_TIER, GIT_ENV, GROUND_TRUTH, HERE, LOGBOOK_HEAD, LOGBOOK_ONCE, LOGBOOK_TWICE, MD_FILLER, OIL_SECTION, PROVE_CASES_YAML, PROVE_RULES_YAML, ROUTES_YAML, SIZES
from .sources import BELLCARD_PY, BELLS_MD, BELLS_PY, FOGCARD_PY, LOGBOOK_PY, REPORT_PY, STORMCARD_PY, WEATHER_MD, WEATHER_PY
from .verify import verify  # noqa: F401
