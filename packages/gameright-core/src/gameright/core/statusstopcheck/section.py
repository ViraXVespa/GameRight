from __future__ import annotations
from datetime import datetime, timezone
from ..statuspacket import _iso


PROVENANCE = (
    "the stand-down record read from {path} at {at}, "
    "and every claim judged against the live reads "
    "that one run took — the record is verified, "
    "never edited"
)


def compute_section(
    entries: list[dict], record: str, moment: datetime
) -> dict:
    """The check's section over a read record whose
    claims the run has judged (each claim carries its
    verdict). Its state is ``defective`` when any
    entry is malformed, any act stands uncited, or
    any claim does not stand; ``unverified`` when no
    defect stands but a claim's live read could not
    be taken; and ``sound`` otherwise. A record
    carrying no stand-downs is defective, never an
    empty pass."""
    stand_downs: list[dict] = []
    counts = {
        "stand_downs": len(entries),
        "claims": 0,
        "stands": 0,
        "defects": 0,
        "unverified": 0,
    }
    for entry in entries:
        defects = [
            {"kind": "malformed", "detail": detail}
            for detail in entry["defects"]
        ]
        if entry["act"] is not None and not entry["act_cited"]:
            defects.append(
                {
                    "kind": "uncited-act",
                    "detail": (
                        "its act cites no standing event "
                        "— a citation names a date and a "
                        "source (a URL, an issue or PR "
                        "reference, or a commit)"
                    ),
                }
            )
        claims: list[dict] = []
        for claim in entry["claims"]:
            counts["claims"] += 1
            verdict = claim.get("verdict") or {
                "state": "defective",
                "defects": [
                    {
                        "kind": "malformed",
                        "detail": detail,
                    }
                    for detail in claim["defects"]
                ],
                "note": "",
            }
            claim_defects = list(verdict["defects"])
            if verdict["state"] == "stands":
                counts["stands"] += 1
            elif verdict["state"] == "unverified":
                counts["unverified"] += 1
            counts["defects"] += len(claim_defects)
            raw = claim["raw"] if isinstance(claim["raw"], dict) else {}
            claims.append(
                {
                    "class": raw.get("class"),
                    "subject": _claim_subject(raw),
                    "state": verdict["state"],
                    "defects": claim_defects,
                    "note": verdict["note"],
                }
            )
        counts["defects"] += len(defects)
        stand_downs.append(
            {
                "subject": entry["subject"],
                "act": entry["act"],
                "defects": defects,
                "claims": claims,
            }
        )
    if not entries:
        counts["defects"] += 1
    if counts["defects"]:
        state = "defective"
    elif counts["unverified"]:
        state = "unverified"
    else:
        state = "sound"
    return {
        "state": state,
        "stand_downs": stand_downs,
        "counts": counts,
        "record": record,
        "provenance": PROVENANCE.format(
            path=record, at=_iso(moment)
        ),
    }


def _claim_subject(raw: dict) -> str:
    """One claim's subject in its class's own terms:
    the check a gates claim names, the list a
    classify claim names, the derivation a route
    claim names, the desk a queues claim names."""
    kind = raw.get("class")
    if kind == "gates":
        return str(raw.get("check") or "")
    if kind == "classify":
        return str(raw.get("list") or "")
    if kind == "route":
        return str(raw.get("derivation") or "")
    if kind == "queues":
        return str(raw.get("desk") or "")
    if kind == "rows":
        return str(raw.get("read") or "workers")
    return ""


def unverified_section(
    record: str, problem: str, moment: datetime
) -> dict:
    """The section for a record that could not be
    read: the state is ``unverified`` and the problem
    is named — never an empty board reported as
    sound."""
    return {
        "state": "unverified",
        "stand_downs": [],
        "counts": {
            "stand_downs": 0,
            "claims": 0,
            "stands": 0,
            "defects": 0,
            "unverified": 0,
        },
        "problem": problem,
        "record": record,
        "provenance": PROVENANCE.format(
            path=record, at=_iso(moment)
        ),
    }


def section_lines(section: dict) -> list[str]:
    """The verdict in plain words: every stand-down
    named with its act, every claim named with its
    state, every defect named with its kind and its
    reason, in the family the defect stands in — a
    stand-down act's reader sees the whole board."""
    lines: list[str] = []
    if section["state"] == "unverified" and "problem" in section:
        lines.append(
            f"Stop check: the record at {section['record']} "
            f"could not be read ({section['problem']}), so "
            "the stand-downs are unverified — no stand-down "
            "act should close on a record this run did "
            "not read."
        )
        return lines
    for stand_down in section["stand_downs"]:
        name = stand_down["subject"] or "(unnamed stand-down)"
        for defect in stand_down["defects"]:
            lines.append(
                f"Stop check: {name} — defect "
                f"[{defect['kind']}]: {defect['detail']}"
            )
        for claim in stand_down["claims"]:
            label = f"{name} · {claim['class']} claim"
            if claim.get("subject"):
                label += f" ({claim['subject']})"
            if claim["state"] == "stands":
                lines.append(
                    f"Stop check: {label} — stands. "
                    f"{claim['note']}"
                )
            elif claim["state"] == "unverified":
                lines.append(
                    f"Stop check: {label} — UNVERIFIED: "
                    f"{claim['note']}"
                )
            for defect in claim["defects"]:
                lines.append(
                    f"Stop check: {label} — defect "
                    f"[{defect['kind']}]: {defect['detail']}"
                )
    if not section["stand_downs"]:
        lines.append(
            "Stop check: the record carries no "
            "stand-downs — a record that names none "
            "checks nothing, and the run does not pass "
            "over it."
        )
    return lines
