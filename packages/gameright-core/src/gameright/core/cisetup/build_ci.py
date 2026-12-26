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
from .already_current import _already_current, _differs_refusal, _written_lines
from .check_ci import _check_ci
from .first_recording_rewrites import _first_recording_rewrites
from .form_name import _form_name
from .managed import _managed, _no_job_surfaces
from .detect_surfaces import detect_surfaces
from .declares_routes import discover_default_branch, job_surfaces, renderable_surfaces
from .read_baseline_bases import read_baseline_bases, read_change_bases, read_gate_offs


def build_ci(
    root: Path, *, check: bool = False, force: bool = False,
    first_recording: bool = False,
) -> Found:
    """Generate (or, with ``check``, drift-read) a tree's CI workflow.

    The managed files — the checks workflow and the sweep
    workflows the tree's settings earn — are written, or
    refused, as one: a differing file blocks the writes
    unless ``force``. The retired auto-render workflow is
    never written and never blocks (issue #1308); in
    ``check`` mode a standing copy is still read, named as
    the retirement's leftover.

    With ``first_recording`` — the starter's block-keeping act
    recorded the tree's platform in this same run (issue #946) —
    a differing file that matches the render under the
    previously-effective, unrecorded stated form is this
    generator's own earlier form: it is rewritten under the
    recorded stated form and named, instead of refusing the
    run as hand-maintained.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to set up CI for")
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
    # The tree's default branch (issue #1010): the generated
    # push triggers name it, so it is discovered here and
    # handed to every render below like the platform.
    default_branch = discover_default_branch(root)
    if problems:
        lines = [
            "The tree's check surfaces could not be read, so no workflow "
            "was generated from them:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append(
            "Fix the declaration named above, then run "
            "`gameright setup ci` again. Nothing was written."
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "surfaces-unreadable", "surfaces": 0},
        )
    _early = _no_job_surfaces(root, surfaces, form)
    if _early is not None:
        return _early

    if (
        not check
        and renderable_surfaces(surfaces)
        and "workflows" not in surfaces
    ):
        # A write run establishes the workflows surface the
        # checks workflow's presence earns (issue #738,
        # re-keyed by issue #1308): the file this run writes
        # is that presence, so the generation is born
        # carrying the surface and agrees with the drift
        # read from the tree's first commit — the
        # generator's own output owes no settle commit for
        # its scoping comment.
        surfaces = [
            key for key in SURFACE_ORDER if key in surfaces or key == "workflows"
        ]

    renderable = renderable_surfaces(surfaces)
    gated = gated_surfaces(surfaces, guards, form)
    fields = {
        "workflow": WORKFLOW_REL,
        "sweep_workflow": SWEEP_WORKFLOW_REL,
        "surfaces": ",".join(surfaces),
        "form": _form_name(form),
        "gated": ",".join(gated),
        "unwired": ",".join(unwired_surfaces(surfaces, form)),
        "baseline_bases": ",".join(
            f"{key}={baseline_bases[key]}" for key in sorted(baseline_bases)
        ),
        "change_bases": ",".join(
            f"{key}={change_bases[key]}" for key in sorted(change_bases)
        ),
        "gate_off": ",".join(sorted(gate_offs)),
        "provisioning": provisioning_field(provisioning),
        "jobs": len(job_surfaces(surfaces, form)),
        "version": __version__,
        "changed": 0,
    }


    managed = _managed(
        platform, provisioning, platform, root, surfaces, form, guards,
        baseline_bases, change_bases, gate_offs, default_branch, renderable,
    )

    if check:
        return _check_ci(root, managed, fields, form, provisioning, platform, default_branch)

    differing = [rel for rel, text, existing in managed if existing is not None and existing != text]
    rewritten: list[str] = []
    _kind, _r0, _r1 = _first_recording_rewrites(differing, rewritten, first_recording, platform, force, managed, provisioning, root, surfaces, form, guards, baseline_bases, change_bases, gate_offs, default_branch, renderable)
    if _kind == "return":
        return _r0
    differing = _r0
    rewritten = _r1
    _early = _differs_refusal(differing, force, fields)
    if _early is not None:
        return _early
    _early = _already_current(managed, surfaces, form, gated, fields, provisioning)
    if _early is not None:
        return _early

    written: list[tuple[str, bool]] = []  # (rel, overwrote an existing file)
    for rel, text, existing in managed:
        if existing == text:
            continue
        try:
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode("utf-8"))
        except OSError as exc:
            return Found(
                lines=[
                    f"The workflow could not be written to {root / rel}: "
                    f"{exc.strerror or exc}. The generation stopped "
                    "partway; re-run to complete it."
                ],
                status="FAIL",
                fields={**fields, "error": "write-failed", "changed": len(written)},
            )
        written.append((rel, existing is not None))

    lines = []
    _written_lines(lines, written, surfaces, form, gated, renderable, provisioning)
    for rel in rewritten:
        lines.append(
            f"{rel}: re-stated — the standing file was this "
            "generator's own form under the previously-effective, "
            "unrecorded stated form, and this run records the "
            f"tree's platform ({platform}) for the first time, so "
            "the file is rewritten under the recorded stated form."
        )
    lines.append(
        "The files are yours from here: edit them freely, and run "
        "`gameright setup ci --check` any time to see the drift "
        "from a fresh generation."
    )
    return Found(
        lines=lines, status="PASS", fields={**fields, "changed": len(written)}
    )
