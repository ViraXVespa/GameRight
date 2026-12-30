from __future__ import annotations


def _change_baseline_lines(
    check: str,
    rel: str,
    ref: str,
    recorded: dict[str, int],
    standing: dict[str, int],
    new: dict[str, int],
    grown: dict[str, int],
    stale: dict[str, int],
    measured: dict[str, int],
) -> list[str]:
    """The change judgement's report lines for the size half:
    the standing ratchet's rows, with the standing the change
    form gives them (issue #2841, GR #2675's design) — new,
    grown and stale alike are measurement, the weekly
    consolidation act's working list, and no row is the
    change's debt or its failure. `measured` is every file
    the check walked (issue #924), as in _baseline_lines."""
    lines = [
        f"change baseline: {rel} as it stands at {ref} records "
        f"{len(recorded)} standing file(s); "
        f"{len(standing)} stand as recorded"
    ]
    for path, size in sorted(new.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"NEW\t{size}\t{path} — over the limit and not in "
            f"the baseline at {ref}; the new entry is "
            "measurement for the weekly consolidation act"
        )
    for path, size in sorted(grown.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"GREW\t{size}\t{path} — the baseline at {ref} "
            f"records {recorded[path]} bytes; the growth is "
            "measurement for the weekly consolidation act"
        )
    for path, banked in sorted(stale.items()):
        now = measured.get(path)
        if now is not None:
            lines.append(
                f"STALE\t{path} — the baseline at {ref} records "
                f"{banked} bytes, the file now stands at "
                f"{now} bytes; the shrink banks at landing, "
                "not in this change"
            )
        else:
            lines.append(
                f"STALE\t{path} — the baseline at {ref} records "
                f"{banked} bytes, the file is gone; the shrink "
                "banks at landing, not in this change"
            )
    if new or grown:
        lines.append(
            "The growth above is measurement, not this "
            "change's debt: on a change the size judges "
            "report the movement, and the weekly "
            "consolidation act writes the claims for the "
            "week's standing growth in one pass — no claim "
            "is asked of this change and no re-save stands "
            "in its course. The chain's verdict on the "
            "movement is a landing-act signal on main"
        )
    return lines


def _change_dupe_baseline_lines(
    check: str,
    rel: str,
    ref: str,
    recorded: dict[str, list[str]],
    standing: dict[str, list[str]],
    new: dict[str, list[str]],
    grown: dict[str, list[str]],
    stale: dict[str, list[str]],
    current: dict[str, list[str]],
) -> list[str]:
    """The change judgement's report lines for the dupe half,
    mirroring the size half's rows and verdicts."""
    lines = [
        f"change baseline dupes: {rel} as it stands at {ref} "
        f"records {len(recorded)} duplicate basename(s); "
        f"{len(standing)} stand as recorded"
    ]
    for base, paths in sorted(new.items()):
        lines.append(
            f"DUPE-NEW\t{base}\t" + " | ".join(paths)
            + f" — duplicate basename not in the baseline at {ref}"
        )
    for base, paths in sorted(grown.items()):
        lines.append(
            f"DUPE-GREW\t{base}\t" + " | ".join(paths)
            + f" — the baseline at {ref} records "
            + " | ".join(recorded[base])
            + "; more paths than recorded is measurement "
            "for the weekly consolidation act"
        )
    for base, seen in sorted(stale.items()):
        now = current.get(base)
        now_desc = " | ".join(now) if now else "resolved or gone"
        lines.append(
            f"DUPE-STALE\t{base}\t— the baseline at {ref} "
            f"records {' | '.join(seen)}, the dupe now stands "
            f"at {now_desc}; the shrink banks at landing, not "
            "in this change"
        )
    if new or grown:
        lines.append(
            "The duplicate above is measurement, not this "
            "change's debt: on a change the size judges "
            "report the movement, and the weekly "
            "consolidation act writes the claims for the "
            "week's standing growth in one pass — no claim "
            "is asked of this change and no re-save stands "
            "in its course. The chain's verdict on the "
            "movement is a landing-act signal on main"
        )
    return lines


def _change_component_baseline_lines(
    check: str,
    rel: str,
    ref: str,
    recorded: dict[str, int],
    standing: dict[str, int],
    new: dict[str, int],
    grown: dict[str, int],
    stale: dict[str, int],
    current: dict[str, int],
) -> list[str]:
    """The change judgement's report lines for the component
    tier, mirroring the size half's rows and verdicts."""
    lines = [
        f"change baseline components: {rel} as it stands at "
        f"{ref} records {len(recorded)} component total(s); "
        f"{len(standing)} stand as recorded"
    ]
    for name, total in sorted(new.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"COMPONENT-NEW\t{total}\t{name} — a declared "
            f"component's total is not in the baseline at {ref}"
        )
    for name, total in sorted(grown.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"COMPONENT-GREW\t{total}\t{name} — the baseline "
            f"at {ref} records {recorded[name]} bytes; the "
            "growth is measurement for the weekly "
            "consolidation act"
        )
    for name, banked in sorted(stale.items()):
        now = current.get(name)
        now_desc = f"{now} bytes" if now is not None else "no longer declared"
        lines.append(
            f"COMPONENT-STALE\t{name} — the baseline at {ref} "
            f"records {banked} bytes, the component now stands "
            f"at {now_desc}; the shrink banks at landing, not "
            "in this change"
        )
    if new or grown:
        lines.append(
            "The subsystem's growth above is measurement, "
            "not this change's debt: on a change the size "
            "judges report the movement, and the weekly "
            "consolidation act writes the claims for the "
            "week's standing growth in one pass — no claim "
            "is asked of this change and no re-save stands "
            "in its course. The chain's verdict on the "
            "movement is a landing-act signal on main"
        )
    return lines
