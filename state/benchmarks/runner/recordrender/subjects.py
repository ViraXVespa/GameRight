from __future__ import annotations
from .matrix import _render_prompt_matrix
from .setups import _render_setups
from .boot import render_boot_subject


def render_subject(subject: str, rows: list[dict]) -> list[str]:
    lines = [f"## {subject}", ""]
    setups = [r for r in rows if r["kind"] == "setup" and r["subject"] == subject]
    runs = [r for r in rows if r["kind"] == "run" and r["subject"] == subject]
    if not setups and not runs:
        lines += ["No runs yet.", ""]
        return lines

    setup_cost = _render_setups(setups, lines)

    _render_prompt_matrix(runs, setup_cost, lines)


    lines += [
        "Break-even is an estimate, not a promise: setup cost ÷ savings per "
        "job, assuming savings stay roughly constant per similar job. See "
        "the suite README for the protocol and confounds.",
        "",
    ]
    return lines


def render_summary(rows: list[dict]) -> str:
    """The summary's full text for a record: header, the
    MCP-unavailable standing note when such runs are present,
    the no-runs preamble when the record is empty, and one
    section per subject (boot-battery subjects render through
    render_boot_subject)."""
    subjects = sorted({r["subject"] for r in rows} | {"open-rpg-guard"})
    out = [
        "# Benchmark results",
        "",
        "Rendered by `runner/record.py render` from the results "
        "record's rows — the State schema in the design database "
        "since GR #3068 (the results files before it). "
        "Do not edit by hand — record rows and re-render.",
        "",
        "Scope: the subjects are real adopted trees at realistic "
        "scale; these figures measure those repos and jobs, and "
        "generalize only as more subjects and jobs are added.",
        "",
    ]
    mcp_unavailable = [r for r in rows if r.get("kind") == "run"
                       and r.get("env_mcp") == "unavailable"]
    if mcp_unavailable:
        out += [
            "**MCP-unavailable runs present (†).** Some with-arm runs "
            "below were recorded with `env_mcp: unavailable`: those "
            "runs measure the CLI surface only (the same generated "
            "registry the MCP surface serves). The MCP-enabled "
            "comparison for those cells is still owed — and runnable "
            "under the corrected bar (ruling, 2026-12-13): "
            "`env_mcp: verified` means the server attached to the "
            "session, its tools discoverable in the session's MCP "
            "catalog, and a harness-dispatched call round-tripped, "
            "with the attach mechanism named on the row.",
            "",
        ]
    if not rows:
        out += [
            "**No runs yet.** The suite is specified and its checks are "
            "calibrated; the first paired trials run after the GameRight "
            "release carrying the canonical adoption prompt (0.1.1) is "
            "published, since the measured setup is that published prompt.",
            "",
            "The hypothesis under test (not a conclusion): full adoption "
            "costs more up front than simple adoption and saves more per "
            "job. Each subject runs a two-prompt matrix (a direct prompt "
            "and a loose one, same job, same check); the tables report, "
            "per prompt and tier: setup cost, per-job cost, savings per "
            "job vs WITHOUT, break-even repetitions, and drift observed.",
            "",
        ]
    for subject in subjects:
        subject_runs = [r for r in rows if r["kind"] == "run"
                        and r["subject"] == subject]
        if subject_runs and all(r.get("battery") == "boot-context"
                                for r in subject_runs):
            out += render_boot_subject(subject, rows)
        else:
            out += render_subject(subject, rows)
    return "\n".join(out)
