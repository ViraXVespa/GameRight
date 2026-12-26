from __future__ import annotations
from pathlib import Path
from .. import __version__, contract
from ..cideviations import (
    DECLARATIONS_REL,
    deviated_render,
    judge_remainders,
    judge_workflow,
    read_deviations,
    read_remainders,
    unchecked_deviations,
)
from ..ciform import CiForm, CoupledForm, HomeForm, detect_ci_form
from ..ciprovision import (
    provisioning_field,
    provisioning_note,
    read_provisioning,
)
from ..found import Found, _git, _missing_root, _root, _subset_scan_problem, _walk, code_roots, file_types, git_stand_down, github_stand_down, parse_routes, read_routes
from .doc_2 import AUTORENDER_WORKFLOW_REL, CLAIMS_SWEEP_WORKFLOW_REL, SWEEP_WORKFLOW_REL, WORKFLOW_REL
from .surface_titles import BASELINES_NOTE, CLAIMS_SWEEP_NOTE, DEPS_NOTE, ISSUE_SORT_NOTE, PR_SWEEP_NOTE, SHOWCASE_NOTE, WORKFLOWS_NOTE
from .form_name import _form_notes, _unwired_notes
from .declares_routes import _read_existing


def _check_ci(
    root: Path,
    managed: list[tuple[str, str, str | None]],
    fields: dict,
    form: CiForm = None,
    provisioning=None,
    platform: str | None = None,
    default_branch: str = "main",
) -> Found:
    """The drift read for ``build_ci``: every managed file, reported."""
    checks = list(managed)
    # The retired auto-render workflow (issue #1308) is
    # never a managed expectation — no generation produces
    # it — but a standing copy still joins the read, named
    # as the retirement's leftover (the empty expectation
    # below): its authoring role is retired, and the file's
    # presence is the one drift this read reports about it.
    existing = _read_existing(root / AUTORENDER_WORKFLOW_REL)
    if existing is not None:
        checks.append((AUTORENDER_WORKFLOW_REL, "", existing))

    deviations, deviation_problems = read_deviations(root)
    remainders, remainder_problems = read_remainders(root)
    declaration_problems = deviation_problems + [
        problem
        for problem in remainder_problems
        if problem not in deviation_problems
    ]
    if declaration_problems:
        lines = [
            f"The tree's declared CI deviations "
            f"({DECLARATIONS_REL}) could not be read, so the "
            "drift read cannot judge against them:"
        ]
        lines += [f"  problem: {problem}" for problem in declaration_problems]
        lines.append(
            "Fix the declaration named above, then run the "
            "check again. Nothing was written."
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={**fields, "error": "deviations-unreadable"},
        )
    by_file: dict[str, list] = {}
    for deviation in deviations:
        by_file.setdefault(deviation.file, []).append(deviation)

    lines: list[str] = []
    error: str | None = None
    checked_files: set[str] = set()
    in_effect_all: list = []
    for rel, text, existing in checks:
        if existing is None:
            lines.append(f"No workflow at {rel} under {root}.")
            lines.append(
                "Run `gameright setup ci` (without --check) to "
                "generate it. Nothing was written."
            )
            error = error or (
                "workflow-missing"
                if rel == WORKFLOW_REL
                else "sweep-missing"
                if rel == SWEEP_WORKFLOW_REL
                else "claims-sweep-missing"
                if rel == CLAIMS_SWEEP_WORKFLOW_REL
                else "issue-sort-missing"
            )
        elif text == "" and existing is not None:
            lines.append(
                f"{rel} is installed, but the auto-render's "
                "authoring role is retired (issue #1308): CI "
                "authors nothing, and no fresh generation "
                "produces this file. The surfaces it kept fresh "
                "are regenerated at commit time by the "
                "pre-commit hook (`gameright setup hooks`) and "
                "their freshness is read by `gameright setup "
                "verify`."
            )
            lines.append(
                "Delete the file. Nothing was written."
            )
            error = error or "autorender-retired"
        elif by_file.get(rel):
            judgement = judge_workflow(
                rel, text, existing, by_file[rel], __version__
            )
            lines += judgement.lines
            if judgement.error:
                error = error or judgement.error
            in_effect_all += judgement.in_effect
            checked_files.add(rel)
        elif existing == text:
            lines.append(
                f"{rel} is what this tree and gameright "
                f"{__version__} would generate — no drift."
            )
            checked_files.add(rel)
        else:
            lines.append(
                f"{rel} differs from what this tree and "
                f"gameright {__version__} would generate: the tree's "
                "check surfaces or the generating version have moved "
                "since it was written, or it was edited by hand."
            )
            lines.append(
                "Hand edits are yours to keep — the file is owned "
                "once generated. To regenerate instead, run "
                "`gameright setup ci --force`. Nothing was written."
            )
            error = error or (
                "workflow-stale"
                if rel == WORKFLOW_REL
                else "sweep-stale"
                if rel == SWEEP_WORKFLOW_REL
                else "claims-sweep-stale"
                if rel == CLAIMS_SWEEP_WORKFLOW_REL
                else "issue-sort-stale"
            )
            checked_files.add(rel)
    unchecked = unchecked_deviations(deviations, checked_files)
    if unchecked:
        lines += unchecked
        error = error or "deviation-stale"
    # The remainder records (issue #1734): the register's
    # account of the hand-owned workflows standing outside
    # the generated set — each named file must stand in
    # the tree, and the records in effect are named here.
    remainder_lines, remainders_in_effect, remainder_error = (
        judge_remainders(root, remainders)
    )
    lines += remainder_lines
    if remainder_error:
        error = error or remainder_error
    if remainders_in_effect:
        fields = {
            **fields,
            "remainders": ",".join(
                f"{r.file}:{r.kind}" for r in remainders_in_effect
            ),
        }
    if "deps" in fields["surfaces"].split(","):
        lines.append(DEPS_NOTE)
    if "showcase" in fields["surfaces"].split(","):
        lines.append(SHOWCASE_NOTE)
    if "baselines" in fields["surfaces"].split(","):
        lines.append(BASELINES_NOTE)
    if "workflows" in fields["surfaces"].split(","):
        lines.append(WORKFLOWS_NOTE)
    if "pr-sweep" in fields["surfaces"].split(","):
        lines.append(PR_SWEEP_NOTE)
    if "affected-tests" in fields["surfaces"].split(","):
        note = provisioning_note(provisioning)
        if note:
            lines.append(note)
    if "claims-sweep" in fields["surfaces"].split(","):
        lines.append(CLAIMS_SWEEP_NOTE)
    if "issue-sort" in fields["surfaces"].split(","):
        lines.append(ISSUE_SORT_NOTE)
    lines += _unwired_notes(fields["surfaces"].split(","), form)
    gated_field = fields.get("gated", "")
    lines += _form_notes(
        form, gated_field.split(",") if gated_field else []
    )
    if in_effect_all:
        fields = {
            **fields,
            "deviations": ",".join(
                f"{d.file}:{d.job}:{d.action}" for d in in_effect_all
            ),
        }
    if error:
        return Found(lines=lines, status="FAIL", fields={**fields, "error": error})
    return Found(lines=lines, status="PASS", fields=fields)
