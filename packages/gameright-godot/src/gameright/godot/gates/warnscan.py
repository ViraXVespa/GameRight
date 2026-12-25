from __future__ import annotations
import re
from pathlib import Path
from gameright.core.found import Found, _missing_root
from . import runner
from .runner import DEFAULT_SMOKE_TIMEOUT, GodotRun, _negative_timeout, _no_godot, _not_a_project, _resolved, godot_bin
from .warnlog import WarnFinding, parse_warn_log
from .baseline import _baseline_rows, _merge_area_findings
from .areas import _WARNSCAN_AREAS
from .report import _warnscan_report
from .save import _warnscan_save
from .compare import _warnscan_compare


def _warnscan_area_selection(
    spec: str | None,
) -> tuple[list[str], Found | None]:
    """The areas a --areas spec selects, or the refusal for a bad one.

    No spec selects every area. An unknown name — or a spec naming
    nothing — refuses before anything runs: a sweep scoped to an
    area that does not exist would scan nothing and call it clean.
    """
    names = [name for name, _ in _WARNSCAN_AREAS]
    if spec is None:
        return names, None
    picked = [p for p in re.split(r"[,\s]+", spec.strip()) if p]
    bad = [p for p in picked if p not in names]
    if bad or not picked:
        what = (
            f"unknown warnscan area(s): {', '.join(bad)}"
            if bad
            else "--areas named no areas"
        )
        return [], Found(
            lines=[
                f"{what} — the scan's areas are {', '.join(names)} "
                "(see --list). Nothing was run."
            ],
            status="FAIL",
            fields={"error": "unknown-area", "areas": ",".join(bad)},
        )
    return [n for n in names if n in picked], None


def _bad_repeat(repeat: int) -> Found | None:
    """The refusal for a --repeat under 1, or None when it is sane."""
    if repeat >= 1:
        return None
    return Found(
        lines=[
            f"--repeat must be 1 or more, got {repeat}: a sweep that "
            "runs zero times scans nothing and would call the silence "
            "clean. Nothing was run."
        ],
        status="FAIL",
        fields={"error": "bad-repeat", "repeat": repeat},
    )


def _warnscan_document(
    root: Path,
    *,
    status: str,
    sweeps: list[dict[str, GodotRun]],
    findings: list[WarnFinding],
    presence: dict[tuple[str, str, str], int],
    repeat: int,
    new_rows: list[dict],
    fixed_rows: list[dict],
    notes: list[str],
    baseline: str | None,
) -> str:
    """The findings as a Markdown document (the demo's --out-md):
    the same facts the report prints, in the form a reader keeps."""
    out = [
        f"# warnscan findings — {root}",
        "",
        f"- verdict: {status}",
        f"- sweeps: {repeat}",
        "- runs: " + "; ".join(
            ", ".join(f"{name} {run.status}" for name, run in sweep.items())
            for sweep in sweeps
        ),
        f"- findings: {len(findings)} distinct "
        f"({sum(f.count for f in findings)} lines)",
        "",
        "## Findings",
        "",
    ]
    if findings:
        out += ["| kind | finding | site | lines |"
                + (" sweeps |" if repeat > 1 else ""),
                "| --- | --- | --- | --- |" + (" --- |" if repeat > 1 else "")]
        for f in findings:
            row = (
                f"| {f.kind} | {f.msg[:140].replace('|', '/')} "
                f"| {f.site} | {f.count} |"
            )
            if repeat > 1:
                row += f" {presence.get(f.key, 0)} of {repeat} |"
            out.append(row)
    else:
        out.append("No findings.")
    if baseline:
        out += ["", f"## Baseline diff (vs {baseline})", ""]
        out += [f"NEW\t{r['area']}\t{r['kind']}\t{r['norm'][:140]}"
                for r in new_rows]
        out += [f"FIXED\t{r['area']}\t{r['kind']}\t{r['norm'][:140]}"
                for r in fixed_rows]
        if not new_rows and not fixed_rows:
            out.append("No differences.")
        out += [f"- {note}" for note in notes]
    return "\n".join(out) + "\n"


def warnscan(
    root: Path,
    *,
    baseline: str | None = None,
    save_baseline: str | None = None,
    timeout: int = DEFAULT_SMOKE_TIMEOUT,
    godot: str | None = None,
    areas: str | None = None,
    list_areas: bool = False,
    repeat: int = 1,
    out_md: str | None = None,
) -> Found:
    """Run the project headless, parse its output, diff vs a baseline."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    if (bad := _bad_repeat(repeat)) is not None:
        return bad
    root = _resolved(root)
    if not root.is_dir():
        return _missing_root(root, "a project to scan")
    if not (root / "project.godot").is_file():
        return _not_a_project(root, "warnscan")
    selected, refusal = _warnscan_area_selection(areas)
    if refusal is not None:
        return refusal
    project_text = (root / "project.godot").read_text(encoding="utf-8", errors="replace")
    has_main = bool(re.search(r"run/main_scene\s*=", project_text))
    if list_areas:
        lines = [
            "warnscan areas — the runs a sweep performs "
            "(--areas selects among them):",
        ]
        lines += [f"{name} — {desc}" for name, desc in _WARNSCAN_AREAS]
        if not has_main:
            lines.append(
                "boot will not run on this tree: project.godot "
                "declares no main scene."
            )
        return Found(
            lines=lines,
            fields={"areas": ",".join(name for name, _ in _WARNSCAN_AREAS)},
        )
    exe = godot_bin(godot)
    if exe is None:
        return _no_godot("warnscan")

    # The sweep runs once per repeat (the flakiness pass): each area
    # runs in every sweep, and the scan reads the union — a finding
    # seen in any sweep stands in the scan, and its presence count
    # (in how many sweeps it appeared) names it intermittent when
    # it did not appear in all of them.
    sweeps: list[dict[str, GodotRun]] = []
    for _ in range(repeat):
        runs: dict[str, GodotRun] = {}
        if "import" in selected:
            runs["import"] = runner._run_godot(
                exe, root,
                ["--headless", "--editor", "--import", "--path", str(root),
                 "--quit"],
                timeout,
            )
        if "boot" in selected and has_main:
            runs["boot"] = runner._run_godot(
                exe, root,
                ["--headless", "--audio-driver", "Dummy", "--path", str(root),
                 "--quit-after", "30"],
                timeout,
            )
        sweeps.append(runs)

    # Each run is parsed on its own so every finding keeps the area
    # (the run — import, boot) that produced it; baselines are scoped
    # per area, as the demo's were. The report and the no-baseline
    # verdict read the merged list, exactly as the joined parse read.
    findings_by_area: dict[str, list[WarnFinding]] = {}
    presence: dict[tuple[str, str, str], int] = {}
    for runs in sweeps:
        seen: set[tuple[str, str, str]] = set()
        for name, run in runs.items():
            parsed = parse_warn_log(run.text)
            findings_by_area[name] = _merge_area_findings(
                {name: findings_by_area.get(name, []), "sweep": parsed}
            )
            seen |= {f.key for f in parsed}
        for key in seen:
            presence[key] = presence.get(key, 0) + 1
    findings = _merge_area_findings(findings_by_area)
    rows_by_area = {
        name: _baseline_rows(area_findings, name)
        for name, area_findings in findings_by_area.items()
    }
    rows = [row for area_rows in rows_by_area.values() for row in area_rows]
    by_kind: dict[str, int] = {}
    for finding in findings:
        by_kind[finding.kind] = by_kind.get(finding.kind, 0) + 1

    lines, dead = _warnscan_report(
        sweeps, findings, by_kind, presence, repeat, areas, selected, has_main
    )

    saved = _warnscan_save(
        save_baseline, lines, findings, findings_by_area, rows, repeat, presence
    )
    if isinstance(saved, Found):
        return saved
    new_rows, fixed_rows, notes = saved

    compared = _warnscan_compare(
        baseline, lines, findings, rows_by_area, findings_by_area, sweeps, dead
    )
    if isinstance(compared, Found):
        return compared
    new_rows, fixed_rows, notes, failed = compared
    status = "FAIL" if failed else "PASS"
    fields: dict = {
        "findings": len(findings),
        "new": len(new_rows),
        "fixed": len(fixed_rows),
        "godot": str(exe),
    }
    if areas is not None:
        fields["areas"] = ",".join(selected)
    if repeat > 1:
        fields["repeat"] = repeat
    if out_md:
        doc_target = Path(out_md).expanduser()
        document = _warnscan_document(
            root,
            status=status,
            sweeps=sweeps,
            findings=findings,
            presence=presence,
            repeat=repeat,
            new_rows=new_rows,
            fixed_rows=fixed_rows,
            notes=notes,
            baseline=baseline,
        )
        try:
            doc_target.parent.mkdir(parents=True, exist_ok=True)
            doc_target.write_text(document, encoding="utf-8")
        except OSError as exc:
            return Found(
                lines=lines + [
                    f"findings document could not be written to "
                    f"{doc_target}: {exc.strerror or exc}"
                ],
                status="FAIL",
                fields=fields,
            )
        lines.append(f"findings document: {doc_target}")
        fields["document"] = str(doc_target)
    return Found(lines=lines, status=status, fields=fields)
