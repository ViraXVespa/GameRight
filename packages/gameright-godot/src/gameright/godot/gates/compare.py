from __future__ import annotations
import json
from pathlib import Path
from gameright.core.found import Found
from .runner import GodotRun
from .warnlog import WarnFinding, _HARD_KINDS
from .baseline import _baseline_diff



def _warnscan_compare(
    baseline: str | None,
    lines: list[str],
    findings: list[WarnFinding],
    rows_by_area: dict[str, list[dict]],
    findings_by_area: dict[str, list[WarnFinding]],
    sweeps: list[dict[str, GodotRun]],
    dead: list[str],
):
    """Diff against the baseline, or judge hard findings; a refusal comes back as the Found to return."""
    new_rows: list[dict] = []
    fixed_rows: list[dict] = []
    notes: list[str] = []
    if baseline:
        base_path = Path(baseline).expanduser()
        if not base_path.is_file():
            return Found(
                lines=lines + [f"baseline not found: {base_path}"],
                status="FAIL",
                fields={"findings": len(findings), "new": 0, "fixed": 0},
            )
        try:
            base_data = json.loads(base_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return Found(
                lines=lines + [f"baseline is not readable JSON: {base_path}"],
                status="FAIL",
                fields={"findings": len(findings), "new": 0, "fixed": 0},
            )
        if not isinstance(base_data, list) or not all(isinstance(r, dict) for r in base_data):
            return Found(
                lines=lines + [f"baseline is not a list of findings: {base_path}"],
                status="FAIL",
                fields={"findings": len(findings), "new": 0, "fixed": 0},
            )
        # FIXED is judged only for areas whose runs finished
        # cleanly — in every sweep, when the scan repeats: an area
        # that did not run (or died trying) cannot report fixes —
        # its baseline rows stand unjudged, and the diff notes say
        # so (demo: rows from areas not run are not FIXED).
        clean_areas = {
            name
            for name in findings_by_area
            if all(
                not sweep[name].timed_out and sweep[name].exit_code == 0
                for sweep in sweeps
                if name in sweep
            )
        }
        new_rows, fixed_rows, notes = _baseline_diff(
            base_data, rows_by_area, clean_areas
        )
        lines.append(
            f"baseline diff: {len(new_rows)} new finding(s), "
            f"{len(fixed_rows)} fixed"
        )
        lines += [
            f"NEW\t{r['area']}\t{r['kind']}\t{r['norm'][:140]}"
            + (f"\t({r['site']})" if r["site"] else "")
            for r in new_rows[:10]
        ]
        lines += [
            f"FIXED\t{r['area']}\t{r['kind']}\t{r['norm'][:140]}"
            + (f"\t({r['site']})" if r["site"] else "")
            for r in fixed_rows[:10]
        ]
        lines += notes
        failed = bool(new_rows) or bool(dead)
    else:
        hard = [f for f in findings if f.kind in _HARD_KINDS]
        failed = bool(hard) or bool(dead)
        if hard:
            lines.append(f"{len(hard)} hard finding(s) fail the scan (no baseline given)")
    return new_rows, fixed_rows, notes, failed
