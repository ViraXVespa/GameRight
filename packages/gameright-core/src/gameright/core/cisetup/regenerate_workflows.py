from __future__ import annotations
from pathlib import Path
from .. import __version__, contract
from ..ciform import CiForm, CoupledForm, HomeForm, detect_ci_form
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
from .. import generate, platformfact, scenarioprofile
from ..ciprovision import (
    provisioning_field,
    provisioning_note,
    read_provisioning,
)
from ..found import Found, _git, _missing_root, _root, _subset_scan_problem, _walk, code_roots, file_types, git_stand_down, github_stand_down, parse_routes, read_routes
from .doc_2 import SWEEP_WORKFLOW_REL, WORKFLOW_REL
from .render_invocation import _apply_deviations
from .form_name import _form_name
from .declares_routes import _read_existing, discover_default_branch, renderable_surfaces
from .detect_surfaces import detect_surfaces
from .read_baseline_bases import read_baseline_bases, read_change_bases, read_gate_offs
from .render_sweep_workflow import render_sweep_workflow


def regenerate_workflows(root: Path) -> Found:
    """Regenerate a tree's generated CI workflows, and verify
    the regeneration clean.

    The regeneration for the workflows surface (issue
    #738): the checks workflow is rewritten from the tree's
    detected surfaces with this generator, and the sweep
    workflows beside it whenever they stand — their
    presence is the tree's standing setup, and creating one
    is the setup command's office, never the
    regeneration's. (The retired auto-render workflow is
    not regenerated: its authoring role is retired, issue
    #1308, and a standing copy is the retirement's
    leftover, named by ``setup ci --check``.)
    The verification is the property the read checks:
    after the write, the standing files are read back
    against a fresh generation, so a PASS says the set is
    clean (the committed copies equal a fresh generation)
    and settled (a further generation would change
    nothing). A tree whose declarations cannot be read
    regenerates nothing, in plain words.

    The generation a tree is held to is the render *as
    deviated* (issue #1412): where the tree declares
    deviations (``design/ci-deviations.toml``, issue
    #846), the expected text is the fresh generation with
    the declarations applied — declared-removed jobs
    absent, declared-added jobs carried over from the
    standing file — and the regeneration writes that
    render, never the undeviated pair. A declaration
    whose premise has died fails the regeneration in the
    drift read's named stale form, before anything is
    written."""
    if not root.is_dir():
        return _missing_root(root, "a tree to regenerate CI workflows for")
    surfaces, problems = detect_surfaces(root)
    form, guards, form_problems = detect_ci_form(root)
    for problem in form_problems:
        if problem not in problems:
            problems.append(problem)
    baseline_bases, base_problems = read_baseline_bases(root)
    for problem in base_problems:
        if problem not in problems:
            problems.append(problem)
    change_bases, change_problems = read_change_bases(root)
    for problem in change_problems:
        if problem not in problems:
            problems.append(problem)
    gate_offs, gate_problems = read_gate_offs(root)
    for problem in gate_problems:
        if problem not in problems:
            problems.append(problem)
    provisioning, provisioning_problems = read_provisioning(root)
    for problem in provisioning_problems:
        if problem not in problems:
            problems.append(problem)
    # The tree's recorded platform (issue #946): the runner
    # form follows it, and a platform with no
    # stated runner form refuses generation here, in
    # the same plain words, before anything is written.
    platform = platformfact.recorded_platform(root)
    try:
        platformfact.runner_form(platform)
    except ValueError as exc:
        problems.append(str(exc))
    if problems:
        lines = [
            "The tree's check surfaces could not be read, so no "
            "workflow was regenerated:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append("Nothing was written.")
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "surfaces-unreadable", "surfaces": 0},
        )
    # The tree's default branch (issue #1010): the generated
    # push triggers name it, so it is discovered here and
    # handed in like the platform.
    default_branch = discover_default_branch(root)
    expected = [
        (WORKFLOW_REL, render_workflow(surfaces, __version__, form, guards, baseline_bases, change_bases, provisioning, platform, default_branch, verify=bool(renderable_surfaces(surfaces)), gate_offs=gate_offs)),
    ]
    if (root / SWEEP_WORKFLOW_REL).is_file():
        # The sweep's workflow (issue #838) rides the
        # regeneration on the same terms: its presence is
        # the tree's standing sweep setup, and creating it
        # is the setup command's office, never the
        # regeneration's.
        expected.append(
            (
                SWEEP_WORKFLOW_REL,
                render_sweep_workflow(__version__, form, platform),
            )
        )
    _kind, _r0, _r1, deviations_by_file = _apply_deviations(root, expected, surfaces)
    if _kind == "return":
        return _r0
    expected = _r0
    in_effect = _r1
    fields = {
        "workflow": WORKFLOW_REL,
        "sweep_workflow": SWEEP_WORKFLOW_REL,
        "surfaces": ",".join(surfaces),
        "form": _form_name(form),
        "gated": ",".join(gated_surfaces(surfaces, guards, form)),
        "unwired": ",".join(unwired_surfaces(surfaces, form)),
        "baseline_bases": ",".join(
            f"{key}={baseline_bases[key]}" for key in sorted(baseline_bases)
        ),
        "change_bases": ",".join(
            f"{key}={change_bases[key]}" for key in sorted(change_bases)
        ),
        "gate_off": ",".join(sorted(gate_offs)),
        "provisioning": provisioning_field(provisioning),
        "version": __version__,
        "changed": 0,
    }
    if in_effect:
        fields["deviations"] = ",".join(
            f"{d.file}:{d.job}:{d.action}" for d in in_effect
        )
    lines: list[str] = []
    changed = 0
    for rel, text in expected:
        if _read_existing(root / rel) == text:
            if rel in deviations_by_file:
                lines.append(
                    f"{rel} is already what this tree and "
                    f"gameright {__version__} generate, as "
                    "deviated by the tree's declared "
                    "deviations — no drift."
                )
            else:
                lines.append(
                    f"{rel} is already what this tree and gameright "
                    f"{__version__} generate — no drift."
                )
            continue
        try:
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode("utf-8"))
        except OSError as exc:
            return Found(
                lines=[
                    f"The workflow could not be written to {root / rel}: "
                    f"{exc.strerror or exc}. The regeneration stopped "
                    "partway; re-run to complete it."
                ],
                status="FAIL",
                fields={**fields, "error": "write-failed", "changed": changed},
            )
        changed += 1
        lines.append(
            f"Regenerated {rel} from this tree's check surfaces "
            f"(gameright {__version__})."
        )
    for rel, text in expected:
        if _read_existing(root / rel) != text:
            lines.append(
                f"{rel} still differs from a fresh generation after "
                "regeneration, so the regeneration did not settle."
            )
            return Found(
                lines=lines,
                status="FAIL",
                fields={**fields, "error": "regeneration-not-clean", "changed": changed},
            )
    if in_effect:
        lines.append(
            "Verified clean: the standing workflows are a "
            "fresh generation of this tree's check surfaces, "
            "as deviated by the tree's declared deviations:"
        )
        lines += [
            f"  declared: {deviation.describe()}"
            for deviation in in_effect
        ]
    else:
        lines.append(
            "Verified clean: the standing workflows are a fresh "
            "generation of this tree's check surfaces."
        )
    return Found(lines=lines, status="PASS", fields={**fields, "changed": changed})
