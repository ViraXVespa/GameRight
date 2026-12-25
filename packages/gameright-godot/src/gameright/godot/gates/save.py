from __future__ import annotations
import json
from pathlib import Path
from gameright.core.found import Found
from .warnlog import WarnFinding
from .areas import _WARNSCAN_AREAS



def _warnscan_save(
    save_baseline: str | None,
    lines: list[str],
    findings: list[WarnFinding],
    findings_by_area: dict[str, list[WarnFinding]],
    rows: list[dict],
    repeat: int,
    presence: dict[tuple[str, str, str], int],
):
    """Save the baseline when asked; a refusal comes back as the Found to return."""
    new_rows: list[dict] = []
    fixed_rows: list[dict] = []
    notes: list[str] = []
    if save_baseline:
        target = Path(save_baseline).expanduser()
        # A save writes the areas this scan ran. When some area did
        # not run (scoped by --areas, or boot with no main scene to
        # run), an existing baseline's rows for the uncovered areas
        # are kept: a partial scan may refresh what it saw, it may
        # not erase what it did not.
        uncovered = [
            name for name, _ in _WARNSCAN_AREAS
            if name not in findings_by_area
        ]
        kept: list[dict] = []
        if uncovered and target.is_file():
            try:
                existing = json.loads(target.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                existing = None
            if not isinstance(existing, list) or not all(
                isinstance(r, dict) for r in existing
            ):
                return Found(
                    lines=lines + [
                        f"baseline at {target} exists but is not "
                        "readable JSON; this scan did not cover "
                        f"area(s) {', '.join(uncovered)}, so saving "
                        "over it would lose their rows. Fix or remove "
                        "the file, or save to a new path. Nothing "
                        "was written."
                    ],
                    status="FAIL",
                    fields={"findings": len(findings), "new": 0, "fixed": 0},
                )
            kept = [
                r for r in existing
                if str(r.get("area") or "") not in findings_by_area
            ]
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps(kept + rows, indent=1) + "\n", encoding="utf-8"
            )
        except OSError as exc:
            return Found(
                lines=lines + [
                    f"baseline could not be saved to {target}: "
                    f"{exc.strerror or exc}"
                ],
                status="FAIL",
                fields={"findings": len(findings), "new": 0, "fixed": 0},
            )
        lines.append(f"baseline saved: {target} ({len(kept) + len(rows)} findings)")
        if uncovered and kept:
            lines.append(
                "scoped save: this scan covered "
                f"{', '.join(sorted(findings_by_area))}; {len(kept)} "
                f"row(s) for the area(s) it did not cover "
                f"({', '.join(uncovered)}) were kept from the "
                "existing baseline — a partial scan does not erase "
                "the areas it did not run."
            )
        elif uncovered:
            lines.append(
                "scoped save: this baseline holds rows for "
                f"{', '.join(sorted(findings_by_area))} only — "
                f"{', '.join(uncovered)} "
                f"{'has' if len(uncovered) == 1 else 'have'} no rows "
                "in it, so their findings will count as new against "
                "this baseline."
            )
        if repeat > 1:
            shaky = [
                r for r in rows
                if presence.get((r["kind"], r["norm"], r["site"]), 0) < repeat
            ]
            if shaky:
                lines.append(
                    f"the saved rows are the union over {repeat} "
                    f"sweeps; {len(shaky)} of them are intermittent "
                    f"(seen in fewer than {repeat} sweeps) and stand "
                    "in the baseline — a later scan reports them "
                    "fixed only when no sweep sees them."
                )
    return new_rows, fixed_rows, notes
