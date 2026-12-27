from __future__ import annotations
from ..docssize import DOCS_SIZE_BYTES


PROVE_RULES_FILE = "design/prove_rules.yaml"


# The failure classes a check's failures can carry (demo:
# check_prove's DRIFT / CLAIM / STALE). They are verdict vocabulary,
# not severities — they say what *kind* of disagreement a failure is,
# so a reader (or another agent's procedure) can key on the kind:
#
#   drift  a derived surface no longer matches the source it derives
#          from: generated files stale against the registry, routes
#          naming docs that are not in the tree, the CLI parser
#          missing a registered command.
#   claim  a doc's claim about itself disagrees with its own record:
#          a lifecycle declared not-started over a body carrying a
#          settled decision, a status word outside the vocabulary
#          the tree's indexes declare.
#   stale  a surface goes on naming a thing that has been superseded
#          or retired: docs invoking a ``gameright`` command that
#          no longer exists.
#
# A check whose failures are none of these — the size caps, the
# tree's own selftests, the runtime gate — carries no class: its
# failures are plain failures, and dressing them in a class would
# claim a semantics they do not have.
#
# The diff-semantic checks (issue #546) carry the classes in the
# demo's original diff sense, one class each: diff-drift's
# removed name still named in the tree is drift, diff-claim's
# new comment naming an untouched module is claim, diff-stale's
# untouched dependent repeating changed prose is stale. The two
# senses share the words because they share the shape — a
# surface disagreeing with its record — judged over different
# surfaces: the tree's derived surfaces above, the diff itself
# there.
FAILURE_CLASSES = ("drift", "claim", "stale")


# The checks the umbrella can select, in its long-standing run order.
# script-cap and gd-load live on the Godot side; the umbrella reaches
# them by name, so the ruleset names them too.
PROVE_CHECK_NAMES = (
    "script-cap",
    "gd-load",
    "file-cap",
    "floor-check",
    "word-ban",
    "load-graph",
    "docs-size",
    "contracts",
    "catalogs",
    "mcp-parity",
    "conditional-deps",
    "diff-drift",
    "diff-claim",
    "diff-stale",
    "selftests",
)


# The system that implements each check — the code-map row the
# check's verdicts answer to (issue #1008). The split is the one
# prove.py's header states: the generic half lives in this
# package; script-cap and gd-load live on the Godot side. The
# umbrella reads the tree's row→door join (design/routes.yaml's
# `systems:` lists, via doorjoin) over this table to stamp each
# verdict line with its owning door. This table names only
# which row a check is — whose it is stays the tree's
# stated form, read at emission, never guessed here.
CHECK_SYSTEMS = {
    "script-cap": "gameright-godot",
    "gd-load": "gameright-godot",
    "file-cap": "gameright-prove",
    "floor-check": "gameright-prove",
    "word-ban": "gameright-prove",
    "load-graph": "gameright-prove",
    "docs-size": "gameright-prove",
    "contracts": "gameright-prove",
    "catalogs": "gameright-prove",
    "mcp-parity": "gameright-prove",
    "conditional-deps": "gameright-prove",
    "diff-drift": "gameright-prove",
    "diff-claim": "gameright-prove",
    "diff-stale": "gameright-prove",
    "selftests": "gameright-prove",
}


# The job, within a check's governing door, that the check's
# verdicts answer to (issue #1227) — the job half of the
# door.job address the verdict lines carry, beside the door
# the join above states. The division is prove's own, the
# one the prove manual's headings state: the engine-free
# checks of its static-checks section (contracts, catalogs,
# mcp-parity, load-graph, docs-size, file-cap, selftests), with
# floor-check beside them, are that job's; the diff-semantic
# detectors judge the
# change set itself, which is the selection's own surface;
# script-cap is the Godot door's job of its own name, and
# gd-load stands among its runtime gates. Like CHECK_SYSTEMS,
# this table names only which job a check is — whether the
# address stands is the map's stated form: doorjoin stamps
# door.job only where the joined door actually carries the
# named job, and the door alone where it does not, so a tree
# whose doors divide their work differently keeps the door
# stamp it declares and no guessed job.
CHECK_JOBS = {
    "script-cap": "script-cap",
    "gd-load": "runtime-gates",
    "file-cap": "static-checks",
    "floor-check": "static-checks",
    "word-ban": "static-checks",
    "load-graph": "static-checks",
    "docs-size": "static-checks",
    "contracts": "static-checks",
    "catalogs": "static-checks",
    "mcp-parity": "static-checks",
    "conditional-deps": "static-checks",
    "diff-drift": "selection",
    "diff-claim": "selection",
    "diff-stale": "selection",
    "selftests": "static-checks",
}


# The default ruleset: what a tree with no design/prove_rules.yaml
# gets. The triggers stay the built-in conditions in prove_diff
# (they are conditions on the change set's shape, not data); the
# data here is each check's failure classes and, for docs-size, its
# limit and its tiers. A tree's ruleset overrides entries per
# check — it can disable a check, replace its trigger with `when`
# path patterns, reclass its failures, retune the docs-size
# limit, declare docs-size tiers (issue #279), state a
# check always-run (issue #747: the tree's always-run set — the
# check runs on every change set, its trigger no longer deciding),
# declare docs-size components for the size checks'
# component tier (issue #748; file-cap's components live in
# design/routes.yaml, beside its file types), and stand a
# size check's gate down (issue #1751: `gate: off` on
# docs-size, file-cap or script-cap — the check measures and
# reports in full, and its failure fails no run, on every
# surface the declaration reaches).
DEFAULT_PROVE_RULES: dict[str, dict] = {
    "script-cap": {"classes": ()},
    "gd-load": {"classes": ()},
    "file-cap": {"classes": ()},
    "floor-check": {"classes": ()},
    "load-graph": {"classes": ("claim", "drift")},
    "docs-size": {
        "classes": (),
        "limit": DOCS_SIZE_BYTES,
        "tiers": (),
        "components": (),
    },
    "contracts": {"classes": ("drift",)},
    "catalogs": {"classes": ("drift",)},
    "mcp-parity": {"classes": ("drift",)},
    "conditional-deps": {"classes": ("drift",)},
    "diff-drift": {"classes": ("drift",)},
    "diff-claim": {"classes": ("claim",)},
    "diff-stale": {"classes": ("stale",)},
    "word-ban": {"classes": ("stale",)},
    "selftests": {"classes": ()},
}


_RULE_ENTRY_KEYS = (
    "enabled",
    "when",
    "classes",
    "limit",
    "tiers",
    "allow",
    "always",
    "components",
    "baseline-base",
    "change-base",
    "gate",
)
