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
    the standing ratchet's rows, with the verdicts the change
    form gives them — new and grown are the change's own debt,
    and a stale row names its remedy as the landing's, not the
    change's. `measured` is every file the check walked
    (issue #924), as in _baseline_lines."""
    lines = [
        f"change baseline: {rel} as it stands at {ref} records "
        f"{len(recorded)} standing file(s); "
        f"{len(standing)} stand as recorded"
    ]
    for path, size in sorted(new.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"NEW\t{size}\t{path} — over the limit and not in "
            f"the baseline at {ref}"
        )
    for path, size in sorted(grown.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"GREW\t{size}\t{path} — the baseline at {ref} "
            f"records {recorded[path]} bytes; growth the change "
            "does not declare is the change's own debt"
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
            "The change is judged on its own debt: the growth "
            "above stands undeclared in this change. Growth is "
            "declared in the act that causes it, as one of the "
            "change's own steps — the baseline re-saved with "
            "the raise pair (--allow-raise \"<reason>\" "
            "--raise-issue #<issue>), and the growth checks "
            "re-run against current main before the change is "
            "pushed — so the claim stands in the change and "
            "the landing honours it"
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
            + "; more paths than recorded, undeclared, is the "
            "change's own debt"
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
            "The change is judged on its own debt: the duplicate "
            "above stands undeclared in this change. A duplicate "
            "is declared in the act that causes it, as one of the "
            "change's own steps — the baseline re-saved with "
            "the raise pair (--allow-raise \"<reason>\" "
            "--raise-issue #<issue>), and the growth checks "
            "re-run against current main before the change is "
            "pushed — so the claim stands in the change and "
            "the landing honours it"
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
            f"at {ref} records {recorded[name]} bytes; growth "
            "the change does not declare is the change's own debt"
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
            "The change is judged on its own debt: the "
            "subsystem's total above stands undeclared in this "
            "change. Growth is declared in the act that causes "
            "it, as one of the change's own steps — the baseline "
            "re-saved with the raise pair (--allow-raise "
            "\"<reason>\" --raise-issue #<issue>), and the "
            "growth checks re-run against current main before "
            "the change is pushed — so the claim stands in "
            "the change and the landing honours it"
        )
    return lines
