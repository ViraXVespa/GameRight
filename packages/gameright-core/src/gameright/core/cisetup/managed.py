from __future__ import annotations
from pathlib import Path
from .. import __version__, contract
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
from ..found import Found, _git, _missing_root, _root, _subset_scan_problem, _walk, code_roots, file_types, git_stand_down, github_stand_down, parse_routes, read_routes
from .surface_titles import BASELINES_NOTE, DEPS_NOTE, SHOWCASE_NOTE, WORKFLOWS_NOTE
from .doc_2 import BASELINE_RELS, CHANGELOG_REL, CLAIMS_SWEEP_WORKFLOW_REL, CODE_MAP_REL, DEPS_REL, ISSUE_SORT_WORKFLOW_REL, PROVE_RULES_REL, ROADMAP_REL, ROUTES_REL, SHOWCASE_SCRIPT_REL, SHOWCASE_SITE_REL, SWEEP_WORKFLOW_REL, TASKS_REL, UNRELEASED_REL, WORKFLOW_REL
from .declares_routes import _read_existing, job_surfaces
from .form_name import _unwired_note
from .render_claims_sweep_workflow import render_claims_sweep_workflow
from .render_issue_sort_workflow import render_issue_sort_workflow
from .render_sweep_workflow import render_sweep_workflow


# (rel, fresh text, existing text) for each file this run manages.
# The construction is a closure over the run's other inputs so
# the differs classification below can render the same surfaces
# under the previously-effective stated form (issue #946).
def _managed(
    render_platform: str | None, provisioning, platform, root: Path, surfaces,
    form, guards, baseline_bases, change_bases, gate_offs, default_branch,
    renderable,
) -> list[tuple[str, str, str | None]]:
    prov = (
        provisioning
        if render_platform == platform
        else provisioning._replace(platform=render_platform or "linux")
    )
    built: list[tuple[str, str, str | None]] = [
        (WORKFLOW_REL, render_workflow(surfaces, __version__, form, guards, baseline_bases, change_bases, prov, render_platform, default_branch, verify=bool(renderable), gate_offs=gate_offs), _read_existing(root / WORKFLOW_REL))
    ]
    if "pr-sweep" in surfaces:
        # The sweep's workflow (issue #838) is managed
        # whenever the tree carries the sweep's settings —
        # no flag gates it: the settings file is the opt-in,
        # and the generation the file earns stands or drifts
        # with the checks workflow's own discipline.
        built.append(
            (
                SWEEP_WORKFLOW_REL,
                render_sweep_workflow(__version__, form, render_platform),
                _read_existing(root / SWEEP_WORKFLOW_REL),
            )
        )
    if "claims-sweep" in surfaces:
        # The claims sweep's workflow (issue #837), on
        # the same discipline as the PR sweep's: the
        # settings file is the opt-in, and the generation
        # it earns is managed beside the checks workflow.
        built.append(
            (
                CLAIMS_SWEEP_WORKFLOW_REL,
                render_claims_sweep_workflow(__version__, form, render_platform),
                _read_existing(root / CLAIMS_SWEEP_WORKFLOW_REL),
            )
        )
    if "issue-sort" in surfaces:
        # The issue sorter's workflow (issue #841), on
        # the same discipline: the settings file is the
        # opt-in, and the generation it earns is managed
        # beside the checks workflow.
        built.append(
            (
                ISSUE_SORT_WORKFLOW_REL,
                render_issue_sort_workflow(__version__, form, render_platform),
                _read_existing(root / ISSUE_SORT_WORKFLOW_REL),
            )
        )
    return built


def _no_job_surfaces(root, surfaces, form):
    if not job_surfaces(surfaces, form):
        unwired = unwired_surfaces(surfaces, form)
        if unwired:
            lines = [
                "The tree's check surfaces stand, but in the "
                "tree's coupled form none of them wires a job: "
                "each surface's check is registered by a "
                "toolset the coupling declaration does not "
                "consume."
            ]
            lines += [_unwired_note(key) for key in unwired]
            lines.append(
                "Consume the toolsets named above in "
                "coupling.toml, then run `gameright setup ci` "
                "again. Nothing was written."
            )
        elif "deps" in surfaces:
            lines = [
                f"The only check surface found under {root} is the "
                f"tree's {DEPS_REL}.",
                DEPS_NOTE,
                "There is nothing else to wire into CI yet. Adopt "
                "another surface (docs/adopting.md walks through "
                "them), then run `gameright setup ci` again. "
                "Nothing was written.",
            ]
        elif "showcase" in surfaces:
            lines = [
                f"The only check surface found under {root} is the "
                f"tree's showcase site ({SHOWCASE_SCRIPT_REL} and "
                f"the {SHOWCASE_SITE_REL}/ it generates).",
                SHOWCASE_NOTE,
                "There is nothing else to wire into CI yet. Adopt "
                "another surface (docs/adopting.md walks through "
                "them), then run `gameright setup ci` again. "
                "Nothing was written.",
            ]
        elif "workflows" in surfaces:
            lines = [
                f"The only check surface found under {root} is the "
                f"tree's generated CI workflows ({WORKFLOW_REL} and "
                f"the sweep workflows beside it).",
                WORKFLOWS_NOTE,
                "There is nothing else to wire into CI yet. Adopt "
                "another surface (docs/adopting.md walks through "
                "them), then run `gameright setup ci` again. "
                "Nothing was written.",
            ]
        elif "baselines" in surfaces:
            lines = [
                f"The only check surface found under {root} is the "
                f"tree's prove size baselines "
                f"({', '.join(BASELINE_RELS)}).",
                BASELINES_NOTE,
                "There is nothing else to wire into CI yet. Adopt "
                "another surface (docs/adopting.md walks through "
                "them), then run `gameright setup ci` again. "
                "Nothing was written.",
            ]
        else:
            lines = [
                f"No GameRight check surfaces found under {root}: no "
                f"{CHANGELOG_REL} or {UNRELEASED_REL}/ (the changelog scheme), "
                f"no {ROADMAP_REL}, no {CODE_MAP_REL}, no {ROUTES_REL}, no "
                f"{TASKS_REL}/, no {DEPS_REL}, no {PROVE_RULES_REL}, no .gd "
                "files, and no code files under the tree's code roots.",
                "There is nothing to wire into CI yet. Adopt a surface first "
                "(docs/adopting.md walks through them), then run "
                "`gameright setup ci` again. Nothing was written.",
            ]
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "no-surfaces", "surfaces": len(surfaces)},
        )
    return None
