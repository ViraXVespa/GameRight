from __future__ import annotations
from .. import __version__, contract
from ..ciform import CiForm, CoupledForm, HomeForm, detect_ci_form
from ..ciprovision import (
    provisioning_field,
    provisioning_note,
    read_provisioning,
)
from ..found import Found, _git, _missing_root, _root, _subset_scan_problem, _walk, code_roots, file_types, git_stand_down, github_stand_down, parse_routes, read_routes
from .surface_titles import BASELINES_NOTE, CLAIMS_SWEEP_NOTE, DEPS_NOTE, ISSUE_SORT_NOTE, PR_SWEEP_NOTE, SHOWCASE_NOTE, SURFACE_TITLES, WORKFLOWS_NOTE
from .doc_2 import CLAIMS_SWEEP_WORKFLOW_REL, ISSUE_SORT_WORKFLOW_REL, SWEEP_WORKFLOW_REL, WORKFLOW_REL
from .form_name import _form_notes, _unwired_notes
from .declares_routes import job_surfaces


def _already_current(managed, surfaces, form, gated, fields, provisioning):
    if all(existing == text for _rel, text, existing in managed):
        lines = [
            f"{WORKFLOW_REL} is already the workflow this tree "
            f"and gameright {__version__} generate — already set up."
        ]
        if any(rel == SWEEP_WORKFLOW_REL for rel, _text, _existing in managed):
            lines.append(
                f"{SWEEP_WORKFLOW_REL} is likewise current — "
                "the PR sweep is set up too."
            )
        if any(rel == CLAIMS_SWEEP_WORKFLOW_REL for rel, _text, _existing in managed):
            lines.append(
                f"{CLAIMS_SWEEP_WORKFLOW_REL} is likewise current — "
                "the claims sweep is set up too."
            )
        if any(rel == ISSUE_SORT_WORKFLOW_REL for rel, _text, _existing in managed):
            lines.append(
                f"{ISSUE_SORT_WORKFLOW_REL} is likewise current — "
                "the issue sorter is set up too."
            )
        if "deps" in surfaces:
            lines.append(DEPS_NOTE)
        if "showcase" in surfaces:
            lines.append(SHOWCASE_NOTE)
        if "baselines" in surfaces:
            lines.append(BASELINES_NOTE)
        if "workflows" in surfaces:
            lines.append(WORKFLOWS_NOTE)
        if "pr-sweep" in surfaces:
            lines.append(PR_SWEEP_NOTE)
        if "affected-tests" in surfaces:
            note = provisioning_note(provisioning)
            if note:
                lines.append(note)
        lines += _unwired_notes(surfaces, form)
        lines += _form_notes(form, gated)
        return Found(lines=lines, status="PASS", fields=fields)
    return None


def _written_lines(lines, written, surfaces, form, gated, renderable, provisioning):
    for rel, overwrote in written:
        verb = "Regenerated" if overwrote else "Wrote"
        if rel == WORKFLOW_REL:
            if isinstance(form, CoupledForm):
                lines.append(
                    f"{verb} {WORKFLOW_REL}: one job per check surface below "
                    "(each job installs the coupled tree's toolsets and "
                    "reports the version they carry):"
                )
            elif isinstance(form, HomeForm):
                lines.append(
                    f"{verb} {WORKFLOW_REL}: one job per check surface below "
                    "(each job installs this checkout's own build and "
                    "reports its version and head):"
                )
            else:
                lines.append(
                    f"{verb} {WORKFLOW_REL}: one job per check surface below "
                    "(each job installs the latest published gameright and "
                    "reports the version it resolved):"
                )
            lines += [
                f"  {key}: {SURFACE_TITLES[key]}"
                for key in job_surfaces(surfaces, form)
            ]
            if renderable:
                lines.append(
                    "  generated: the generated-surfaces job "
                    "(`gameright setup verify`) — the verify-only "
                    "read over every declared generated surface "
                    "(issue #1307); CI authors nothing."
                )
            if "deps" in surfaces:
                lines.append(DEPS_NOTE)
            if "showcase" in surfaces:
                lines.append(SHOWCASE_NOTE)
            if "baselines" in surfaces:
                lines.append(BASELINES_NOTE)
            if "workflows" in surfaces:
                lines.append(WORKFLOWS_NOTE)
            if "affected-tests" in surfaces:
                note = provisioning_note(provisioning)
                if note:
                    lines.append(note)
            lines += _unwired_notes(surfaces, form)
            lines += _form_notes(form, gated)
        elif rel == SWEEP_WORKFLOW_REL:
            lines.append(
                f"{verb} {SWEEP_WORKFLOW_REL}: on an hourly schedule "
                "and on manual dispatch it sweeps the repo's open "
                "pull requests with `gameright status pr-sweep`, "
                "naming the ones that cannot verify themselves and "
                "the stalled branches that stand cure-ready "
                "(settings: .github/pr-sweep.yml):"
            )
            lines.append(f"  pr-sweep: {SURFACE_TITLES['pr-sweep']}")
            lines.append(PR_SWEEP_NOTE)
        elif rel == CLAIMS_SWEEP_WORKFLOW_REL:
            lines.append(
                f"{verb} {CLAIMS_SWEEP_WORKFLOW_REL}: on claim "
                "events and on an hourly schedule it reconciles "
                "the repo's claim board to the claims ledger "
                "with `gameright status claims-event` and "
                "`gameright status claims-sweep` — the claimed "
                "and active labels following the live claims, "
                "lapses and collisions named on their issues "
                "(settings: .github/claims-sweep.yml):"
            )
            lines.append(f"  claims-sweep: {SURFACE_TITLES['claims-sweep']}")
            lines.append(CLAIMS_SWEEP_NOTE)
        elif rel == ISSUE_SORT_WORKFLOW_REL:
            lines.append(
                f"{verb} {ISSUE_SORT_WORKFLOW_REL}: on issue "
                "events and on an hourly schedule it sorts the "
                "repo's open issues with `gameright status "
                "issue-event` and `gameright status issue-sort` "
                "— the row: label cache following the derivation "
                "records, the default desk applied where no "
                "desk stands, each act named on its issue "
                "(settings: .github/issue-sort.yml):"
            )
            lines.append(f"  issue-sort: {SURFACE_TITLES['issue-sort']}")
            lines.append(ISSUE_SORT_NOTE)
        else:
            lines.append(f"{verb} {rel}.")
        if overwrote:
            lines.append("The previous file was overwritten (--force).")


def _differs_refusal(differing, force, fields):
    if differing and not force:
        lines = [
            f"{rel} already exists and differs from what this tree "
            "would generate, so it was left exactly as it is."
            for rel in differing
        ]
        lines.append(
            "If it is hand-maintained, keep it — nothing needs "
            "to change. To replace it with a fresh generation, "
            "run `gameright setup ci --force`. Nothing was written."
        )
        error = (
            "workflow-differs"
            if differing[0] == WORKFLOW_REL
            else "sweep-differs"
            if differing[0] == SWEEP_WORKFLOW_REL
            else "issue-sort-differs"
            if differing[0] == ISSUE_SORT_WORKFLOW_REL
            else "claims-sweep-differs"
        )
        return Found(lines=lines, status="FAIL", fields={**fields, "error": error})
    return None
