from __future__ import annotations
from .. import (
    changelog,
    changelogland,
    changelogpool,
    generate,
    platformfact,
    watch,
    watchverdict,
)


# The baselines the landing re-derivation recomputes,
# by the check that owns each one's save (#661's set:
# the files the prove checks bank).
BASELINE_CHECKS = {
    "docs-baseline.json": "docs-size",
    "file-cap-baseline.json": "file-cap",
    "script-cap-baseline.json": "script-cap",
}


# The registry surfaces (issue #732): derived from the
# command registry by gameright.core.generate. A conflict
# on one is resolved by regeneration from the merged
# tree, never adjudicated and never flagged — derived
# content carries no decisions (issue #731). Under the
# publish form (GR #2027) the instances stand
# unversioned, so a conflict on one cannot form in a
# tree carrying it; the act's regeneration materializes
# the instances in its own checkout for its verify read,
# and its push carries the versioned state only — git's
# ignore rules enforce the second half.
REGISTRY_SURFACES = {
    "generated/" + name for name in generate.REGISTRY_FILES
}


ENTRY_PREFIX = changelog.UNRELEASED_REL + "/"


CODE_MAP_REL = "design/code-map.md"


# The code map's authored rows source (GR #2027): where
# the tree carries the source/render split, the committed
# file a merge can conflict on is the rows source — the
# map itself stands unversioned as its render.
CODE_MAP_ROWS_REL = "design/code-map-rows.md"


# The shot protocol artifact (issue #737): the godot-shot
# package's generated file, at its package-carried path.
# A checkout that does not carry it re-emits nothing —
# the seam states its absence as no work, the same
# shape as a tree with no code map.
# The benchmark results (issue #739): the rows files the
# tree's recorders append to, under the one directory
# every recorder reads and writes. The record's home in a
# tree carrying a design-database instance is the State
# schema's rows (GR #3068) — the recorders write rows
# there and the summaries render from them — so in such a
# tree no rows files stand for the union to meet; the seam
# stands for trees whose rows still stand as files, which
# is every tree at a landing this one merges into.
BENCHMARK_RESULTS_REL = "state/benchmarks/results"


# The growth ledger (issue #760): the append-only
# record of every upward baseline move, at its
# design-carried path. A checkout that does not carry
# it owes nothing — the mechanism serves repos that
# declare one.
LEDGER_REL = "design/baseline-growth.json"


# The generated CI workflow (issue #738): the file the
# setup ci generator writes, at its workflow-carried path
# (cisetup's WORKFLOW_REL). A checkout that carries it
# not regenerates nothing — the seam states its absence
# as no work. (The autorender workflow stood beside it
# until its authoring role retired, issue #1308; the
# regeneration no longer produces or reads it.)
CI_WORKFLOW_RELS = {
    ".github/workflows/gameright.yml",
}


SHOT_ARTIFACT_REL = (
    "packages/gameright-godot-shot/generated/shot_protocol.json"
)


SHOT_SRC_RELS = (
    "packages/gameright-godot-shot/src",
    "packages/gameright-core/src",
)


RECONCILED = "reconciled"


RECONCILED_TITLE = "reconciled: base merged in"


CORRECTION_COMMIT = (
    "watch: reconciliation corrections — baselines "
    "re-derived at landing, changelog label corrected"
)


MAP_COMMIT = (
    "watch: reconciliation corrections — code map "
    "re-synced at landing"
)


def _is_baseline(path: str) -> bool:
    return path.startswith("design/") and path.rsplit("/", 1)[-1] in BASELINE_CHECKS


def _is_registry_surface(path: str) -> bool:
    return path in REGISTRY_SURFACES


def _is_code_map(path: str) -> bool:
    return path in (CODE_MAP_REL, CODE_MAP_ROWS_REL)


def _is_shot_artifact(path: str) -> bool:
    return path == SHOT_ARTIFACT_REL


def _is_benchmark_rows(path: str) -> bool:
    """A benchmark rows file (issue #739): one of the
    append-only .jsonl files the recorders add rows to."""
    return path.startswith(BENCHMARK_RESULTS_REL + "/") and path.endswith(".jsonl")


def _is_growth_ledger(path: str) -> bool:
    return path == LEDGER_REL


def _is_ci_workflow(path: str) -> bool:
    return path in CI_WORKFLOW_RELS


def _is_entry(path: str) -> bool:
    return path.startswith(ENTRY_PREFIX) and path.endswith(".md")
