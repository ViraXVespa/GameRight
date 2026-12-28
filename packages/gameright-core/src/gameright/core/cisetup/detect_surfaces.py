from __future__ import annotations
from pathlib import Path
from ..ciworkflow import (
    NO_JOB_SURFACES,
    SURFACE_ORDER,
    SURFACE_TOOLSETS,
    _job_setup_steps,
    _plain_job,  # re-exported: the test suite pins its step shape
    _run_lines,
    BASELINE_BASE_CHECKS,
    gated_surfaces,
    render_workflow,
    surface_command,
    unwired_surfaces,
)
from .. import generate, platformfact, protocolsrc, scenarioprofile
from ..found import Found, _git, _missing_root, _root, _subset_scan_problem, _walk, code_roots, file_types, git_stand_down, github_stand_down, parse_routes, read_routes
from ..doclayout import tree_path
from .doc_2 import BASELINE_RELS, CHANGELOG_REL, CLAIMS_SWEEP_CONFIG_REL, CODE_MAP_REL, CODE_MAP_ROWS_REL, DEPS_REL, ISSUE_SORT_CONFIG_REL, PROVE_RULES_REL, ROADMAP_REL, ROUTES_REL, SHOWCASE_SCRIPT_REL, SHOWCASE_SITE_REL, STATUS_CONFIG_REL, SWEEP_CONFIG_REL, TASKS_REL, UNRELEASED_REL, WORKFLOW_REL, baseline_records_stand
from .declares_routes import _declares_doors, _declares_floor, _declares_routes, _has_typed_files


def detect_surfaces(root: Path) -> tuple[list[str], list[str]]:
    """(surfaces, problems) for a tree: the check surfaces it carries.

    Surfaces come back in SURFACE_ORDER. A present-but-unreadable
    declaration (routes.yaml, code_roots, file_types) is a problem,
    not a missing surface: the checks stand on those declarations,
    so the generation stands on them too.
    """
    surfaces: set[str] = set()
    problems: list[str] = []

    if (root / CHANGELOG_REL).is_file() or (root / UNRELEASED_REL).is_dir():
        surfaces.add("changelog")
    if (tree_path(root, ROADMAP_REL)).is_file():
        surfaces.add("roadmap")
    if (tree_path(root, CODE_MAP_REL)).is_file() or (
        tree_path(root, CODE_MAP_ROWS_REL)
    ).is_file():
        # The code-map surface (GR #2027's split form): the
        # map renders at the publish from its authored rows,
        # so the rows' standing earns the surface, not the
        # output's — the showcase surface's rule (issue
        # #1747) carried to the map: a tree whose map stands
        # only as its source still carries the surface.
        surfaces.add("code-map")
    if (root / SHOWCASE_SCRIPT_REL).is_file() and (
        (root / SHOWCASE_SITE_REL).is_dir()
        or (root / "tools/showcase").is_dir()
    ):
        # The showcase surface (issue #736): the tree carries
        # the generator and its sources. The site it renders
        # is a materialized instance (issue #1747) — committed
        # in the form before, unversioned now — so the
        # sources' standing earns the surface, not the
        # output's: a tree whose site was never materialized
        # still carries the surface its generator declares.
        surfaces.add("showcase")
    if any(
        (root / rel).is_file() or baseline_records_stand(root, rel)
        for rel in BASELINE_RELS
    ):
        # The baselines surface (issue #873): the tree
        # carries at least one prove size baseline — derived
        # state the commit-time hook re-derives from the
        # tree, so its place in the checks workflow is the
        # no-job comment and its freshness is the
        # generated-surfaces job's verify read (issue
        # #1307), never a branch's banking. A baseline in
        # the records form (issue #1747) earns the surface
        # by its records' standing: its JSON is their fold,
        # unversioned, and may not stand in the tree at all.
        surfaces.add("baselines")
    if (root / WORKFLOW_REL).is_file():
        # The workflows surface (issue #738): the tree
        # carries the generated checks workflow — its
        # presence is the tree's standing CI setup, the
        # reading the drift check gives the file — so the
        # generated workflows are the commit-time hook's to
        # keep fresh and the verify read's to judge. (The
        # surface was earned by the auto-render workflow's
        # presence while that workflow stood; its authoring
        # role is retired, issue #1308, and the checks
        # workflow is the file that stands in every tree
        # the setup has served.)
        surfaces.add("workflows")
    if (tree_path(root, TASKS_REL)).is_dir():
        surfaces.add("tasks")
    if (root / DEPS_REL).is_file() or (root / "deps").is_dir():
        # A tree's deps declaration stands at its root in either
        # form: a carried deps.toml, or the deps/ fragment folder
        # (issue #2388).
        surfaces.add("deps")

    routes_path = tree_path(root, ROUTES_REL)
    if routes_path.exists():
        data, problem = read_routes(routes_path)
        if problem:
            problems.append(problem)
        else:
            if _declares_doors(data):
                surfaces.add("contracts")
                surfaces.add("load-graph")
            if _declares_routes(data):
                surfaces.add("routes")

    roots, roots_problem = code_roots(root)
    if roots_problem and roots_problem not in problems:
        problems.append(roots_problem)
    types, types_problem = file_types(root)
    if types_problem and types_problem not in problems:
        problems.append(types_problem)
    if not roots_problem and not types_problem:
        extensions = tuple(ext for entry in types for ext in entry.extensions)
        if _has_typed_files(root, roots, extensions):
            surfaces.add("file-cap")

    if any(
        name.endswith(".gd")
        for _dirpath, filenames in _walk(root)
        for name in filenames
    ):
        surfaces.add("script-cap")
    if _declares_floor(root):
        # The floor-check surface (issue #843): the tree
        # declares a language-version floor — a pyproject
        # requires-python naming a >= floor, or a
        # project.godot — the declaration the check itself
        # reads, so detection and the check agree on what
        # earns the job.
        surfaces.add("floor-check")
    if (tree_path(root, PROVE_RULES_REL)).is_file():
        surfaces.add("prove")
    if (root / SWEEP_CONFIG_REL).is_file():
        # The pr-sweep surface (issue #838): the tree
        # carries the sweep's settings file — the tree's
        # opt-in to the sweep, the declaration the sweep
        # command itself reads — so the generation stands
        # the sweep's scheduled workflow beside the checks
        # workflow. No job stands in the checks workflow:
        # the sweep is an actor over open PRs, not a check.
        surfaces.add("pr-sweep")
    if (root / CLAIMS_SWEEP_CONFIG_REL).is_file():
        # The claims-sweep surface (issue #837): the tree
        # carries the sweep's settings file — the tree's
        # opt-in to the claims sweep, the declaration the
        # sweep commands themselves read — so the
        # generation stands the sweep's workflow beside
        # the checks workflow. No job stands in the checks
        # workflow: the sweep is an actor over the repo's
        # issues, not a check.
        surfaces.add("claims-sweep")
    if (root / ISSUE_SORT_CONFIG_REL).is_file():
        # The issue-sort surface (issue #841): the tree
        # carries the sorter's settings file — the tree's
        # opt-in to the sorter, the declaration the sort
        # commands themselves read — so the generation
        # stands the sorter's workflow beside the checks
        # workflow. No job stands in the checks workflow:
        # the sorter is an actor over the repo's issues,
        # not a check.
        surfaces.add("issue-sort")
    if any(
        name.startswith("test_") and name.endswith(".py")
        for _dirpath, filenames in _walk(root)
        for name in filenames
    ):
        # The affected-tests surface (issues #844, #868):
        # the tree carries tests for the selection to
        # select among. A testless tree earns no job — the
        # selection would select nothing on every change,
        # a vacuous green.
        surfaces.add("affected-tests")

    # The coordination checks (issue #556): the shared
    # scenario profile's surfaces, earned by the profile AND
    # the coordination declaration the checks themselves
    # read (design/status.yaml) — over a tree without the
    # declaration each of the three fails in plain words, so
    # the profile alone wires no job. A scenario block naming
    # no profile is a problem, like every broken declaration.
    scenario_name, scenario_problem = scenarioprofile.recorded_scenario(root)
    if scenario_problem:
        problems.append(scenario_problem)
    elif scenario_name == "shared" and (tree_path(root, STATUS_CONFIG_REL)).is_file():
        surfaces.update(("claims", "decisions", "gates"))

    # The registry surfaces (issue #732): detected only in the
    # registry's own source tree. While the outputs stood
    # committed, the committed catalog and the generator
    # witnessed that tree together; under the publish form
    # (GR #2027) the outputs never stand in the source tree
    # at all, so the generator's source alone earns the
    # surface — it is itself the source-tree witness (no
    # adopter tree carries it), and a stray generated/
    # folder without it earns nothing.
    if generate.carries_source(root):
        surfaces.add("registry")

    # The protocol surface (GR #2493): detected only in the
    # protocol source's own tree, by the same witness rule —
    # the templates render at the publish and stand
    # unversioned, so the source alone earns the surface; no
    # adopter tree carries it (the starter renders their
    # protocol docs at the starter act, and no surface
    # stands for them here).
    if protocolsrc.carries_source(root):
        surfaces.add("protocol")

    return [key for key in SURFACE_ORDER if key in surfaces], problems
