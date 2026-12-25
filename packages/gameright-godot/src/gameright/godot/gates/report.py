from __future__ import annotations
from .runner import GodotRun
from .warnlog import WarnFinding
from .areas import _WARNSCAN_AREAS



def _warnscan_report(
    sweeps: list[dict[str, GodotRun]],
    findings: list[WarnFinding],
    by_kind: dict[str, int],
    presence: dict[tuple[str, str, str], int],
    repeat: int,
    areas: str | None,
    selected,
    has_main: bool,
) -> tuple[list[str], list[str]]:
    """The scan's report lines up to the run-failure line, and the dead runs."""
    lines: list[str] = []
    if repeat > 1:
        for i, runs in enumerate(sweeps, 1):
            lines.append(
                f"warnscan sweep {i} of {repeat}: "
                + ", ".join(f"{name} {run.status}" for name, run in runs.items())
            )
    else:
        lines.append(
            "warnscan: "
            + ", ".join(
                f"{name} {run.status}"
                for name, run in sweeps[0].items()
            )
        )
    if areas is not None:
        skipped = [n for n, _ in _WARNSCAN_AREAS if n not in selected]
        lines.append(
            "areas: " + ", ".join(selected)
            + (
                f" (not scanned: {', '.join(skipped)} — their "
                "baseline rows are not judged)"
                if skipped else ""
            )
        )
    if "boot" in selected and not has_main:
        lines.append(
            "area boot did not run: project.godot declares no main "
            "scene (its baseline rows, if any, are not judged)."
        )
    lines.append(
        f"findings: {len(findings)} distinct "
        f"({sum(f.count for f in findings)} lines) — "
        + (", ".join(f"{k}={v}" for k, v in sorted(by_kind.items())) or "none")
    )
    if repeat > 1:
        intermittent = [f for f in findings if presence.get(f.key, 0) < repeat]
        lines.append(
            f"repeat: {repeat} sweeps — "
            f"{len(findings) - len(intermittent)} finding(s) in every "
            f"sweep, {len(intermittent)} intermittent"
        )
    for finding in findings[:15]:
        lines.append(
            f"{finding.kind}\t{finding.msg[:140]}"
            + (f"\t({finding.site})" if finding.site else "")
            + (f"\tx{finding.count}" if finding.count > 1 else "")
            + (
                f"\tintermittent: in {presence.get(finding.key, 0)} "
                f"of {repeat} sweeps"
                if repeat > 1 and presence.get(finding.key, 0) < repeat
                else ""
            )
        )

    # A run that died (nonzero exit, or killed on timeout) produced no
    # trustworthy output to scan: before the relative-root fix, a dead
    # import run parsed to zero findings and this scan PASSed a project
    # it never actually ran. A dead run fails the scan outright,
    # whatever the findings — or the baseline — say.
    dead = [
        f"{name} {run.status}"
        + (f" (sweep {i})" if repeat > 1 else "")
        for i, sweep in enumerate(sweeps, 1)
        for name, run in sweep.items()
        if run.timed_out or run.exit_code != 0
    ]
    if dead:
        lines.append(
            "run failure: " + ", ".join(dead) + " — a run that did not "
            "finish cleanly cannot give a clean scan, so the scan "
            "fails whatever the findings say."
        )

    return lines, dead
