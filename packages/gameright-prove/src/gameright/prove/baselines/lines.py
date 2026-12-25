from __future__ import annotations


def _debt_closing_lines(*, growth: bool, shrink: bool) -> list[str]:
    """The closing lines of a baseline report that found debt
    (issue #1243): the red stated as the change's defect, and
    the same-act accommodation named as the build's step —
    never a cure prescribed for the red. A failure text that
    hands the reader the remedy teaches curing after red;
    the declaration belongs to the act that causes the
    growth, in the same commits, re-checked against current
    main before the change is pushed (the dispatch skill's
    same-act rule, in the check's own words)."""
    lines: list[str] = []
    if growth:
        lines.append(
            "The baseline is the standing debt, not a pardon: the "
            "growth above stands undeclared in this change. Growth "
            "is declared in the act that causes it, as one of the "
            "change's own steps — the baseline re-saved with the "
            "raise pair (--allow-raise \"<reason>\" --raise-issue "
            "#<issue>), and the growth checks re-run against "
            "current main before the change is pushed"
        )
    if shrink:
        lines.append(
            "A shrink stands unbanked: it is banked by the change "
            "that made it, as one of that change's own steps, or "
            "at landing, where the baseline is re-derived from "
            "the landed tree"
        )
    return lines


def _baseline_lines(
    check: str,
    rel: str,
    baseline: dict[str, int],
    standing: dict[str, int],
    new: dict[str, int],
    grown: dict[str, int],
    stale: dict[str, int],
    measured: dict[str, int],
) -> list[str]:
    """The ratchet's report lines, shared by both size checks.
    `measured` is every file the check walked (issue #924):
    a stale row names the file's true standing size when it
    stands, and its going only when it is gone."""
    lines = [
        f"baseline: {rel} records {len(baseline)} standing file(s); "
        f"{len(standing)} stand as recorded"
    ]
    for path, size in sorted(new.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"NEW\t{size}\t{path} — over the limit and not in the baseline"
        )
    for path, size in sorted(grown.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"GREW\t{size}\t{path} — the baseline records "
            f"{baseline[path]} bytes; growth on baselined debt is new debt"
        )
    for path, recorded in sorted(stale.items()):
        now = measured.get(path)
        if now is not None:
            lines.append(
                f"STALE\t{path} — the baseline records {recorded} bytes, "
                f"the file now stands at {now} bytes"
            )
        else:
            lines.append(
                f"STALE\t{path} — the baseline records {recorded} bytes, "
                "the file is gone"
            )
    lines += _debt_closing_lines(
        growth=bool(new or grown), shrink=bool(stale)
    )
    return lines
