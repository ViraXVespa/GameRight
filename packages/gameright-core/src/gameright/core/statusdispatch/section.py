from __future__ import annotations
from datetime import datetime, timezone
from ..found import Found, _root
from ..statuspacket import _gh_json, _iso


CHECK_PROVENANCE = (
    "the dispatch store read from {path} at {at}; every "
    "quote resolved against its cited source in this "
    "run, and every named gate compared with the "
    "approval-gates registry read in this run — the "
    "store is verified, never edited"
)


def compute_section(
    entries: list[dict],
    store: str,
    registry_problem: str | None,
    declared_empty: bool,
    moment: datetime,
) -> dict:
    """The check's section over the read store. Its
    state is ``defective`` when any entry carries a
    defect, ``unverified`` when any entry's source —
    or the registry — could not be read, and ``sound``
    otherwise. A declared store with no entries yet is
    sound at zero, and says so."""
    counts = {
        "entries": len(entries),
        "resolved": 0,
        "own_direction": 0,
        "defects": 0,
        "unverifiable": 0,
        "notes": 0,
    }
    for entry in entries:
        counts["defects"] += len(entry["defects"])
        counts["notes"] += len(entry.get("notes", []))
        if entry.get("unverifiable"):
            counts["unverifiable"] += 1
        elif entry["own_direction"]:
            counts["own_direction"] += 1
        elif not entry["defects"]:
            counts["resolved"] += 1
    if registry_problem is not None:
        counts["unverifiable"] += 1
    if counts["defects"]:
        state = "defective"
    elif counts["unverifiable"]:
        state = "unverified"
    else:
        state = "sound"
    return {
        "state": state,
        "entries": entries,
        "counts": counts,
        "store": store,
        "registry_problem": registry_problem,
        "declared_empty": declared_empty,
        "provenance": CHECK_PROVENANCE.format(
            path=store, at=_iso(moment)
        ),
    }


def unverified_section(store: str, problem: str, moment: datetime) -> dict:
    """The section for a store that could not be read:
    ``unverified``, the problem named — never an empty
    store reported as sound."""
    return {
        "state": "unverified",
        "entries": [],
        "counts": {
            "entries": 0, "resolved": 0, "own_direction": 0,
            "defects": 0, "unverifiable": 1, "notes": 0,
        },
        "store": store,
        "problem": problem,
        "registry_problem": None,
        "declared_empty": False,
        "provenance": CHECK_PROVENANCE.format(
            path=store, at=_iso(moment)
        ),
    }


_DEFECT_WORDS = {
    "malformed": "is malformed: it {detail}",
    "missing-quote": "{detail}",
    "uncited-quote": "{detail}",
    "unresolvable-citation": "{detail}",
    "unresolved-quote": "{detail}",
    "gate-unknown": "{detail}",
    "gate-state-conflict": "{detail}",
}


def section_lines(section: dict) -> list[str]:
    """The verdict in plain words: every entry named
    with its outcome, every defect named with its
    entry and its reason, every note on the record."""
    lines: list[str] = []
    if section.get("problem"):
        lines.append(
            f"Dispatch check: the store at {section['store']} "
            f"could not be read ({section['problem']}), so the "
            "dispatch records are unverified — no brief should "
            "be rendered from a store this run did not read."
        )
        return lines
    for entry in section["entries"]:
        name = entry["name"]
        title = entry["title"] or "(untitled)"
        if entry.get("unverifiable") and not entry["defects"]:
            lines.append(
                f"Dispatch check: {name} · {title} — "
                f"UNVERIFIED: {entry['unverifiable']}."
            )
        elif not entry["defects"]:
            if entry["own_direction"]:
                lines.append(
                    f"Dispatch check: {name} · {title} — "
                    "main's own direction, recorded as such; "
                    "no words of the Author's are claimed."
                )
            else:
                lines.append(
                    f"Dispatch check: {name} · {title} — its "
                    "quote resolves verbatim against its cited "
                    "source."
                )
        for defect in entry["defects"]:
            words = _DEFECT_WORDS[defect["kind"]].format(
                detail=defect["detail"]
            )
            lines.append(f"Dispatch check: {name} · {title} {words}.")
        for note in entry.get("notes", []):
            lines.append(
                f"Dispatch check: {name} · {title} — "
                f"note: {note['detail']}."
            )
    counts = section["counts"]
    if not section["entries"]:
        if section["declared_empty"]:
            lines.append(
                f"Dispatch check: the store at "
                f"{section['store']} stands declared (its "
                "README names it) and carries no entries yet "
                "— new programmes only, nothing retrofitted. "
                "No entry was verified, because none stands; "
                "that is the store's honest state, stated "
                "rather than passed over."
            )
        else:
            lines.append(
                f"Dispatch check: the store at "
                f"{section['store']} carries no entries and "
                "no declaration (a README naming the store) — "
                "the format has drifted, or this is not the "
                "store; the check cannot report a store it "
                "cannot parse."
            )
    if section["registry_problem"] is not None:
        lines.append(
            f"Dispatch check: the approval-gates registry "
            f"could not be read ({section['registry_problem']}), "
            "so the gates half of the check is unverified — "
            "the quotes above stand on their own evidence."
        )
    if section["state"] == "sound" and section["entries"]:
        verb = "stands" if counts["entries"] == 1 else "stand"
        lines.append(
            f"Dispatch check: all {counts['entries']} "
            f"{_entry_word(counts['entries'])} {verb} — "
            f"{counts['resolved']} quote(s) "
            f"resolved, {counts['own_direction']} recorded as "
            "main's own direction, no defect on the store."
        )
    elif section["state"] == "defective":
        lines.append(
            "Dispatch check: the defects above stand in the "
            "store — a brief rendered from a defective entry "
            "would carry words, or a release, the record "
            "does not hold."
        )
    elif section["state"] == "unverified" and not section.get("problem"):
        lines.append(
            "Dispatch check: the unverified reads above stand "
            "— a source this run could not read proves "
            "nothing either way, and no brief should be "
            "rendered from an entry whose quote this run "
            "did not resolve."
        )
    return lines


def _entry_word(count: int) -> str:
    return "entry" if count == 1 else "entries"


def _check_found(section: dict) -> Found:
    counts = section["counts"]
    lines = [
        f"dispatch check over {section['store']} "
        f"({counts['entries']} "
        f"{_entry_word(counts['entries'])}: "
        f"{counts['resolved']} resolved, "
        f"{counts['own_direction']} own-direction, "
        f"{counts['defects']} defect(s), "
        f"{counts['unverifiable']} unverified)",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "state": section["state"],
        "entries": counts["entries"],
        "resolved": counts["resolved"],
        "own_direction": counts["own_direction"],
        "defects": counts["defects"],
        "unverified": counts["unverifiable"],
        "store": section["store"],
    }
    return Found(lines=lines, status=status, fields=fields)
