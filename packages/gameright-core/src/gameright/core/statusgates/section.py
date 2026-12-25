from __future__ import annotations
from datetime import datetime, timezone
from ..statuspacket import _iso
from .registry import STATES


PROVENANCE = (
    "the approval-gates registry read from {path} at "
    "{at}; every entry's shape, state word and release "
    "evidence read from that one read — the registry is "
    "verified, never edited"
)


def compute_section(
    entries: list[dict], registry: str, moment: datetime
) -> dict:
    """The check's section over a read registry. Its
    state is ``defective`` when any entry is malformed,
    names a state outside the vocabulary, or reads
    RELEASED without citing its releasing event — or
    when the registry carries no entries at all — and
    ``sound`` otherwise."""
    gates: list[dict] = []
    counts = {
        "gates": len(entries), "waiting": 0, "released": 0,
        "parked": 0, "defects": 0,
    }
    for entry in entries:
        defects = [
            {"kind": "malformed", "detail": detail}
            for detail in entry["defects"]
        ]
        if entry["state"] is not None:
            if entry["state_word"] not in STATES:
                defects.append(
                    {
                        "kind": "unknown-state",
                        "detail": (
                            f"names state {entry['state_word']!r}, "
                            "which is not in the registry's "
                            "vocabulary (WAITING, RELEASED, PARKED)"
                        ),
                    }
                )
            elif entry["state_word"] == "RELEASED" and not entry["cited"]:
                defects.append(
                    {
                        "kind": "uncited-release",
                        "detail": (
                            "reads RELEASED but its State line "
                            "cites no releasing event — a citation "
                            "names a date and a source (a URL, an "
                            "issue or PR reference, or a commit)"
                        ),
                    }
                )
        if entry["override"] and not entry["override_cited"]:
            defects.append(
                {
                    "kind": "uncited-override",
                    "detail": (
                        "carries an Override field that cites "
                        "nothing — the Author's word recorded "
                        "on the entry names a date and a source "
                        "(a URL, an issue or PR reference, or a "
                        "commit), or the override does not stand"
                    ),
                }
            )
        if entry["state_word"] in STATES:
            counts[entry["state_word"].lower()] += 1
        counts["defects"] += len(defects)
        gates.append(
            {
                "id": entry["id"],
                "title": entry["title"],
                "state": entry["state_word"],
                "override": bool(entry["override"]),
                "override_cited": entry["override_cited"],
                "defects": defects,
            }
        )
    if not entries:
        counts["defects"] += 1
    state = "defective" if counts["defects"] else "sound"
    return {
        "state": state,
        "gates": gates,
        "counts": counts,
        "registry": registry,
        "provenance": PROVENANCE.format(
            path=registry, at=_iso(moment)
        ),
    }


def unverified_section(
    registry: str, problem: str, moment: datetime
) -> dict:
    """The section for a registry that could not be
    read: the state is ``unverified`` and the problem
    is named — never an empty board reported as sound."""
    return {
        "state": "unverified",
        "gates": [],
        "counts": {
            "gates": 0, "waiting": 0, "released": 0,
            "parked": 0, "defects": 0,
        },
        "problem": problem,
        "registry": registry,
        "provenance": PROVENANCE.format(
            path=registry, at=_iso(moment)
        ),
    }


_DEFECT_WORDS = {
    "malformed": "is malformed: it {detail}",
    "unknown-state": "{detail}",
    "uncited-release": "{detail}",
    "uncited-override": "{detail}",
}


def section_lines(section: dict) -> list[str]:
    """The verdict in plain words: every standing gate
    named with its state, every defect named with its
    gate and its reason, and the state itself stated —
    a go-signal reader sees the whole board."""
    lines: list[str] = []
    if section["state"] == "unverified":
        lines.append(
            f"Gates check: the registry at "
            f"{section['registry']} could not be read "
            f"({section['problem']}), so the gates are "
            "unverified — no go-signal should stand on a "
            "registry this run did not read."
        )
        return lines
    for gate in section["gates"]:
        name = f"{gate['id']} · {gate['title']}"
        if not gate["defects"]:
            if gate["state"] == "RELEASED":
                lines.append(
                    f"Gates check: {name} — RELEASED, its "
                    "releasing event cited on the entry."
                )
            elif gate.get("override_cited"):
                lines.append(
                    f"Gates check: {name} — "
                    f"{gate['state']}: the held work stands "
                    "behind its gate, and an override stands "
                    "on the entry — the Author's word, cited, "
                    "releasing this gate for a signal that "
                    "names it."
                )
            else:
                lines.append(
                    f"Gates check: {name} — "
                    f"{gate['state']}: the held work stands "
                    "behind its gate."
                )
        for defect in gate["defects"]:
            words = _DEFECT_WORDS[defect["kind"]].format(
                detail=defect["detail"]
            )
            lines.append(f"Gates check: {name} {words}.")
    counts = section["counts"]
    if not section["gates"]:
        lines.append(
            f"Gates check: the registry at "
            f"{section['registry']} carries no gate entries "
            "in the registry's shape (## G-N · a title, with "
            "Held work, Gate and State fields) — the format "
            "has drifted, or this is not the registry; the "
            "check cannot report a board it cannot parse."
        )
    if section["state"] == "sound":
        lines.append(
            f"Gates check: all {counts['gates']} gate(s) "
            "stand in the registry's vocabulary with their "
            "shape intact "
            f"({counts['waiting']} waiting, "
            f"{counts['released']} released, "
            f"{counts['parked']} parked) — the board above "
            "is the board a go-signal may be read against."
        )
    else:
        lines.append(
            "Gates check: the defects above stand in the "
            "registry — a gate that cannot be read in the "
            "registry's own shape cannot be consulted at "
            "signal time, and no release should be taken "
            "from an entry that does not cite it."
        )
    return lines
