"""The triage report's composition (issue #728).

The remedies each species prescribes, and the report that
``gameright prove triage`` prints over one umbrella run:
every failure speciated from its own check's lines (the
classification lives in ``triage.py``), the remedy each
species present names, and the close-out discipline the
retired skill's third step carried — a red prove is never
answered by disabling a check, widening a ruleset trigger,
weakening a cap, or banking a raise without its record,
and the close-out is a whole-umbrella re-run, not only the
checks remedied. The verdict mirrors the umbrella's: FAIL
while any failure stands speciated, the umbrella's own
status when there is nothing to speciate.
"""

from __future__ import annotations

from gameright.core.found import Found

from .triage import (
    BANKING,
    DEFECT,
    DIVERGENCE,
    INDETERMINATE,
    STALE_SURFACE,
    _sections,
    classify_check,
)

_SPECIES_ORDER = (BANKING, STALE_SURFACE, DIVERGENCE, DEFECT, INDETERMINATE)

_REMEDIES = {
    BANKING: (
        "remedy (baseline banking): bank through the owning "
        "check's own `--save-baseline` — never a hand edit of "
        "the baseline JSON. Stale entries bank on a plain "
        "re-save; new and grown debt is unbaselined — pay it "
        "down, or bank it only as a deliberate raise, with "
        "`--allow-raise` and `--raise-issue` recorded on the "
        "entry"
    ),
    STALE_SURFACE: (
        "remedy (stale generated surface): regenerate the "
        "surface with its owning command (`python -m "
        "gameright.core.generate` inside the checkout for "
        "`generated/`) — never hand-edit it back and never "
        "hand-merge it; on a branch, regenerate on the merged "
        "tree"
    ),
    DIVERGENCE: (
        "remedy (registry divergence): reproduce with the "
        "tree's build — its verdict judges (the prove job's "
        "registry-divergence fallback performs this in CI). "
        "If the tree build fails too, it is not divergence: "
        "its own lines reclassify. Do not regenerate the "
        "surfaces with the lagging build"
    ),
    DEFECT: (
        "remedy (real defect): fix the change set; no "
        "banking, regeneration, or ruleset edit answers it"
    ),
    INDETERMINATE: (
        "remedy (indeterminate): none can be named — the "
        "lines stand as the evidence; speciate by hand from "
        "them, and the gap in the tells is the finding"
    ),
}


def triage_report(umbrella: Found, surface, running) -> Found:
    """The speciation of one umbrella run: (the umbrella's
    Found, the tree catalog's command set or None, the
    running registry's command set) → the triage Found."""
    if umbrella.fields.get("error"):
        lines = [
            "triage: the prove run itself refused — no checks "
            "were run, so no species can be named",
            *umbrella.lines,
            _REMEDIES[INDETERMINATE],
        ]
        return Found(
            lines=lines, status="FAIL",
            fields={"failed": 0, "cases_failed": 0,
                    "indeterminate": 1},
        )
    checks, cases = _sections(umbrella.lines)
    if not checks and not cases:
        status = umbrella.status if umbrella.status in (
            "PASS", "FAIL") else "INFO"
        return Found(
            lines=[
                f"triage: the umbrella stands {umbrella.status} "
                "— no failures to speciate",
                "the close-out is the umbrella's own verdict, "
                "read whole",
            ],
            status=status,
            fields={"failed": 0, "cases_failed": 0},
        )
    entries = []  # (subject, species, rows, detail)
    for name, body in checks:
        for species, rows, detail in classify_check(
            name, body, surface, running
        ):
            entries.append((f"check {name}", species, rows, detail))
    for case_id, verdict, detail in cases:
        entries.append((
            f"case {case_id}", DEFECT, [],
            detail or f"the case stands {verdict} — its judge's "
            "evidence is on the umbrella's face",
        ))
    counts: dict[str, int] = {}
    for _subject, species, _rows, _detail in entries:
        counts[species] = counts.get(species, 0) + 1
    census = ", ".join(
        f"{counts[s]} {s}" for s in _SPECIES_ORDER if counts.get(s)
    )
    lines = [
        f"triage: {len(entries)} failure(s) speciated — {census}"
    ]
    for subject, species, rows, detail in entries:
        lines.append(f"- {subject}: {species} — {detail}")
        lines += [f"  {row}" for row in rows]
    for species in _SPECIES_ORDER:
        if counts.get(species):
            lines.append(_REMEDIES[species])
    lines.append(
        "A red prove is never answered by disabling a check, "
        "widening a ruleset trigger, weakening a cap, or "
        "banking a raise without its `--allow-raise`/"
        "`--raise-issue` record. Close out on the whole "
        "umbrella, not only the checks remedied: re-run "
        "`gameright prove prove` and read the new RESULT line"
    )
    fields: dict = {
        "failed": len(checks), "cases_failed": len(cases),
    }
    for species, key in (
        (BANKING, "banking"), (STALE_SURFACE, "stale_surface"),
        (DIVERGENCE, "divergence"), (DEFECT, "real_defect"),
        (INDETERMINATE, "indeterminate"),
    ):
        if counts.get(species):
            fields[key] = counts[species]
    return Found(lines=lines, status="FAIL", fields=fields)
