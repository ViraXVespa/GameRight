from __future__ import annotations
from ..cideviations import (
    DECLARATIONS_REL,
    deviated_render,
    judge_remainders,
    judge_workflow,
    read_deviations,
    read_remainders,
    unchecked_deviations,
)
from ..found import Found, _git, _missing_root, _root, _subset_scan_problem, _walk, code_roots, file_types, git_stand_down, github_stand_down, parse_routes, read_routes
from .form_name import SCRIPT_RENDER_COMMANDS, TREE_RENDER_SURFACES, WORKFLOWS_RENDER_SURFACES, render_display
from .declares_routes import _read_existing


def render_invocation(key: str) -> str:
    """One renderable surface's render command as invoked, for
    the render lines: the full command, the
    ``gameright`` word included for a CLI render; a script or
    tree render names itself, as no CLI invocation runs it."""
    if (
        key in TREE_RENDER_SURFACES
        or key in SCRIPT_RENDER_COMMANDS
        or key in WORKFLOWS_RENDER_SURFACES
    ):
        return render_display(key)
    return f"gameright {render_display(key)}"


def _apply_deviations(root, expected, surfaces):
    # The tree's declared deviations (issue #846), applied
    # to this path by issue #1412: the expected text for a
    # deviated file is its render as deviated, computed
    # before anything is written, so a declaration whose
    # premise has died refuses the whole regeneration in
    # the drift read's named stale form — never a partial
    # write over a record the tree no longer matches.
    deviations, deviation_problems = read_deviations(root)
    if deviation_problems:
        refusal = [
            f"The tree's declared CI deviations "
            f"({DECLARATIONS_REL}) could not be read, so no "
            "workflow was regenerated against them:"
        ]
        refusal += [
            f"  problem: {problem}" for problem in deviation_problems
        ]
        refusal.append("Nothing was written.")
        return ("return", Found(
            lines=refusal,
            status="FAIL",
            fields={
                "error": "deviations-unreadable",
                "surfaces": len(surfaces),
            },
        ), None, None)
    deviations_by_file: dict[str, list] = {}
    for deviation in deviations:
        deviations_by_file.setdefault(deviation.file, []).append(deviation)
    in_effect: list = []
    if deviations_by_file:
        stale_lines: list[str] = []
        deviated_expected: list[tuple[str, str]] = []
        for rel, text in expected:
            if rel not in deviations_by_file:
                deviated_expected.append((rel, text))
                continue
            deviated_text, stale = deviated_render(
                rel,
                text,
                _read_existing(root / rel),
                deviations_by_file[rel],
            )
            if stale:
                stale_lines += stale
            else:
                deviated_expected.append((rel, deviated_text))
                in_effect += deviations_by_file[rel]
        stale_lines += unchecked_deviations(
            deviations, {rel for rel, _text in expected}
        )
        if stale_lines:
            return ("return", Found(
                lines=stale_lines + ["Nothing was written."],
                status="FAIL",
                fields={
                    "error": "deviation-stale",
                    "surfaces": len(surfaces),
                },
            ), None, None)
        expected = deviated_expected
    return ("ok", expected, in_effect, deviations_by_file)
