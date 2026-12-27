from __future__ import annotations
from pathlib import Path
from ..doclayout import tree_path
from .doc_0 import DOC_0
from .doc_1 import DOC_1


DOC_2 = """One render is unlike the others (issue #732): the registry
surfaces (the generated catalog and the generated MCP tool list),
carried only by the registry's own source tree, derive from the
running code's registry — so the renders regenerate them from
the tree's own code (``generate.run_tree_generate``) and
verify the regeneration clean, instead of dispatching through
the installed CLI the way the roadmap render does. That is
regeneration at commit time for the registry surfaces: derived
content pays no gate tax (issue #731), and the verify read —
not a per-surface job — is the freshness catch for the
committed copies.

The CI workflows themselves (issue #738) are the same shape
turned on the generator: a tree carrying the checks
workflow earns the workflows surface, whose render
regenerates the checks workflow and the sweep workflows
beside it from the tree's own generator, so a check-set
change carries the generator's inputs (the surface
declarations, the job shapes) and never its output. The
regeneration runs the tree's own code where the tree
carries the generator's source, the registry render's
dispatch shape, and the running code where it does not:
an adopter tree carries the generated workflows, never
the generator, and there the installed tool is the
generator of record. No job of its own judges the
workflows' freshness on a PR; the generated-surfaces
job's verify read does (issue #1307), and the drift read
is ``--check`` on the tree.

The tree's declared form (issue #806) varies the
generation, read by :mod:`gameright.core.ciform` from the
declarations the tree commits: a coupled consumer — a
tree whose coupling declaration names a gameright partner
it consumes — gets the coupling installs in place of the
published install, in the checks workflow, and a tree that declares its
guards gets the guard-gated job shape for the surfaces
its registry names. Detection stands on the declarations
the way it stands on the surfaces': a declaration that
stands but cannot be read joins the problems, and the
command fails without writing.

The coupled form stands each surface on the install that
must run it (issue #826): a coupled install carries
exactly the toolsets the coupling declaration names, so a
surface the tree's files earn whose check an unconsumed
toolset registers — script-cap is the godot toolset's;
the doc and prove toolsets own theirs — gets no job,
because the job's own install would not carry the
command: red from its first run, saying nothing about the
tree, the deps shape on the toolset axis. The surface is
detected and reported, a comment stands in the workflow
where the job would have stood, and the verify read
names a surface not verified on the same terms. The published form's
install carries every toolset, so its wiring stands as
it always has.

The workflow text itself — what a job looks like, the step
ordering inside it (the CI direction, issue #259), and the
literal-block-scalar discipline for run steps (issue #272) —
lives in :mod:`gameright.core.ciworkflow`, the rendering half
of this command; this module keeps detection and the
write discipline.
"""


DOC = DOC_0 + DOC_1 + DOC_2


WORKFLOW_REL = ".github/workflows/gameright.yml"


AUTORENDER_WORKFLOW_REL = ".github/workflows/gameright-autorender.yml"


SWEEP_WORKFLOW_REL = ".github/workflows/gameright-pr-sweep.yml"


SWEEP_CONFIG_REL = ".github/pr-sweep.yml"


CLAIMS_SWEEP_WORKFLOW_REL = ".github/workflows/gameright-claims-sweep.yml"


CLAIMS_SWEEP_CONFIG_REL = ".github/claims-sweep.yml"


ISSUE_SORT_WORKFLOW_REL = ".github/workflows/gameright-issue-sort.yml"


ISSUE_SORT_CONFIG_REL = ".github/issue-sort.yml"


# The workflow files the CI generator manages — the set a
# posture stand-down names as left standing when files of
# the family already stand in a tree (issue #1124).
CI_WORKFLOW_RELS = (
    WORKFLOW_REL,
    AUTORENDER_WORKFLOW_REL,
    SWEEP_WORKFLOW_REL,
    CLAIMS_SWEEP_WORKFLOW_REL,
    ISSUE_SORT_WORKFLOW_REL,
)


# The CI setup's stand-down stated form (issue #944): the
# plain-words statement of what the local-git and none
# postures disable, held in one place so the ``setup ci``
# handler and the starter's generation phase (issue #1124)
# speak the same sentence.
CI_STAND_DOWN_DISABLES = (
    "the generated GitHub Actions workflows — this tree's "
    "board does not live on GitHub, so there is no GitHub "
    "CI to set up; the headless commands the workflows "
    "would run still run by hand (docs/setup.md names the "
    "CI-host axis)"
)


CHANGELOG_REL = "CHANGELOG.md"


UNRELEASED_REL = "changelog/unreleased"


ROADMAP_REL = "design/roadmap.yaml"


CODE_MAP_REL = "design/code-map.md"


CODE_MAP_ROWS_REL = "design/code-map-rows.md"


SHOWCASE_SCRIPT_REL = "tools/showcase.py"


SHOWCASE_SITE_REL = "site"


ROUTES_REL = "design/routes.yaml"


TASKS_REL = "design/tasks"


DEPS_REL = "deps.toml"


PROVE_RULES_REL = "design/prove_rules.yaml"


STATUS_CONFIG_REL = "design/status.yaml"


# The prove size baselines (issue #873): the paths the prove
# package states for its three baseline checks,
# restated here because core stands below prove in the
# stack — the same reason read_baseline_bases re-reads the
# ruleset by subset parse. A tree carrying any one of them
# carries the baselines surface: derived state the landing
# re-derives, never a branch-banked copy a check taxes.
BASELINE_RELS = (
    "design/file-cap-baseline.json",
    "design/docs-baseline.json",
    "design/script-cap-baseline.json",
)


# The baselines' records form (issue #1747): a baseline's
# decisions may stand as individual record files under this
# root — state/baseline-records/<baseline name>/*.json —
# with the baseline JSON as their generated fold. The prove
# package's baselinerecords module is the form's authority;
# the directory convention is restated here for detection,
# on the BASELINE_RELS precedent.
BASELINE_RECORDS_REL = "state/baseline-records"


def baseline_records_stand(root: Path, rel: str) -> bool:
    """Whether decision records stand for the baseline at
    rel in this tree — the records form's whole declaration,
    read by directory standing (the fold itself is prove's
    to judge)."""
    name = rel.rsplit("/", 1)[-1]
    if name.endswith(".json"):
        name = name[: -len(".json")]
    folder = tree_path(root, BASELINE_RECORDS_REL) / name
    return folder.is_dir() and any(folder.glob("*.json"))
