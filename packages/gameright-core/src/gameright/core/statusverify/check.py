from __future__ import annotations
from datetime import datetime, timezone
from ..statuspacket import _gh_json, _iso


CHECK_PROVENANCE = (
    "the claims read from {sources} at {at}; every "
    "substrate in a resolvable form re-read in this "
    "run, and every flag-read claim labelled from its "
    "record's own declared kind — the claims are "
    "verified, never edited"
)


def compute_section(
    claims: list[dict],
    sources: list[str],
    source_problems: list[str],
    moment: datetime,
) -> dict:
    """The check's section over the read sources.
    Its state is ``defective`` when any claim
    carries a defect, ``unverified`` when any claim
    is unresolved or unreached, a source could not
    be read, or no map-moving claim stood in the
    sources at all; ``weakened`` when every claim
    stands recorded and resolved but at least one
    is weak; and ``sound`` otherwise."""
    counts = {
        "claims": len(claims),
        "strong": 0,
        "weak": 0,
        "defects": 0,
        "unresolved": 0,
        "unreached": 0,
    }
    for claim in claims:
        if claim["defects"]:
            counts["defects"] += 1
        elif claim["unresolved"]:
            counts["unresolved"] += 1
        elif claim["unreached"]:
            counts["unreached"] += 1
        elif claim["weak"]:
            counts["weak"] += 1
        else:
            counts["strong"] += 1
    if counts["defects"]:
        state = "defective"
    elif (
        counts["unresolved"]
        or counts["unreached"]
        or source_problems
        or not claims
    ):
        state = "unverified"
    elif counts["weak"]:
        state = "weakened"
    else:
        state = "sound"
    return {
        "state": state,
        "claims": claims,
        "counts": counts,
        "sources": sources,
        "source_problems": source_problems,
        "provenance": CHECK_PROVENANCE.format(
            sources=", ".join(sources) or "(none)",
            at=_iso(moment),
        ),
    }


def _claim_lines(claim: dict) -> list[str]:
    """One claim's verdict lines, in plain words:
    its outcome, and for every outcome but the
    strongest, the reason on its face."""
    head = f"Verify check: {claim['text']}"
    block = claim["block"]
    if claim["defects"]:
        return [
            f"{head} — {defect['kind'].upper()}: "
            f"{defect['detail']}."
            for defect in claim["defects"]
        ]
    if claim["unresolved"]:
        return [f"{head} — UNRESOLVED: {claim['unresolved']}."]
    kind_words = (
        "a rendered-state read"
        if block["kind"] == "rendered"
        else "a flag read"
    )
    if claim["unreached"]:
        return [
            f"{head} — recorded; its evidence is "
            f"{kind_words}, and {claim['unreached']}."
        ]
    if claim["weak"]:
        return [
            f"{head} — recorded, and WEAK: it rests on "
            "a flag read of a substrate a rendered read "
            "reaches — the weaker kind, labelled from "
            "its record's own declared kind, and the "
            "label stands on every run: a flag read "
            "never presents as a rendered-state witness."
        ]
    compared = claim["compared"]
    if compared and compared[1] is not None:
        tail = (
            f"; its figure ({compared[0]}) agrees with "
            "the substrate re-read in this run"
        )
    elif compared:
        tail = (
            f"; its figure ({compared[0]}) is of a kind "
            "this substrate does not yield, so it stands "
            "not-compared — the substrate itself was "
            "re-read and resolved"
        )
    else:
        tail = "; its substrate was re-read in this run"
    return [
        f"{head} — recorded; its evidence is "
        f"{kind_words}{tail}."
    ]


def section_lines(section: dict) -> list[str]:
    """The verdict in plain words: every claim named
    with its outcome, every source problem named,
    and the section's state stated with what it
    means for the claims main has accepted."""
    lines: list[str] = []
    for problem in section["source_problems"]:
        lines.append(f"Verify check: {problem}.")
    for claim in section["claims"]:
        lines.extend(_claim_lines(claim))
    counts = section["counts"]
    if not section["claims"] and not section["source_problems"]:
        lines.append(
            "Verify check: the named sources carry no "
            "map-moving claim — nothing stood to be "
            "verified, and the check does not certify "
            "an empty universe."
        )
    if section["state"] == "sound":
        lines.append(
            f"Verify check: all {counts['claims']} "
            "map-moving claim(s) stand recorded on "
            "rendered-state evidence, their substrates "
            "re-read in this run — the acceptances "
            "stand as measured."
        )
    elif section["state"] == "weakened":
        lines.append(
            f"Verify check: every claim stands recorded "
            f"and resolved, and {counts['weak']} of "
            "them rest on flag reads — accepted, and "
            "labelled the weaker kind on the record, "
            "permanently: relay them labelled, never "
            "as rendered-state witnesses."
        )
    elif section["state"] == "defective":
        lines.append(
            "Verify check: the defects above stand in "
            "the claims main has accepted — a claim "
            "named unrecorded was accepted with no "
            "evidence block, and that acceptance, not "
            "the claim's truth, is what this check "
            "records."
        )
    elif section["state"] == "unverified":
        lines.append(
            "Verify check: the unresolved and unreached "
            "claims above stand — a substrate this run "
            "could not read, or cannot reach, proves "
            "nothing either way, and no acceptance "
            "should rest on this run for them."
        )
    return lines
