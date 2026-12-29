from __future__ import annotations
import re


CLASSES = ("gates", "classify", "rows", "queues", "route")

RECORD_REL = "stand-downs.json"

_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")

_SOURCE_RE = re.compile(r"https?://\S+|#\d+|\b[0-9a-f]{7,40}\b")


def _has_citation(text: str) -> bool:
    """A standing-down act's citation: a date, and a
    source — a URL, an issue or PR reference, or a
    commit sha. Either half alone is not a citation:
    a date with no source cannot be followed, and a
    source with no date does not say when the act
    stood. The gates registry's rule, carried whole."""
    return bool(_DATE_RE.search(text)) and bool(
        _SOURCE_RE.search(text)
    )


def _claim_defects(claim: object) -> list[str]:
    """The shape defects one raw claim carries, in
    plain words: not a mapping, a class outside the
    five, or a class's own subject field missing.
    Judgement of a well-shaped claim lives in the
    checks; this reads the grammar the record is
    written in."""
    if not isinstance(claim, dict):
        return ["is not a mapping"]
    kind = claim.get("class")
    if kind not in CLASSES:
        return [
            f"names class {kind!r}, which is not one of "
            "the five (gates, classify, rows, queues, "
            "route)"
        ]
    defects: list[str] = []
    if kind == "gates" and not str(claim.get("check") or ""):
        defects.append("names no check")
    if kind == "classify":
        if not str(claim.get("list") or ""):
            defects.append("names no list")
        kinds = claim.get("kinds")
        if not isinstance(kinds, dict) or not kinds:
            defects.append(
                "carries no kinds — the kinds its header "
                "names, each with the patterns it must "
                "cover"
            )
        else:
            for name, patterns in kinds.items():
                if not isinstance(patterns, list) or not patterns:
                    defects.append(
                        f"kind {name!r} carries no patterns"
                    )
    if kind == "route":
        if not str(claim.get("derivation") or ""):
            defects.append("names no derivation")
        invocations = claim.get("invocations")
        if not isinstance(invocations, list) or not invocations:
            defects.append(
                "names no invocation strings — a route "
                "claim that names none checks nothing"
            )
    if kind == "queues":
        ids = claim.get("ids")
        if not claim.get("whole") and not (
            isinstance(ids, list) and ids
        ):
            defects.append(
                "names neither its parked item ids nor "
                "the whole-lane form"
            )
    return defects


def parse_record(data: object) -> list[dict]:
    """The record's stand-down entries, in file order.
    The record is a list of entries, or a mapping
    carrying them under ``stand_downs``. Each entry:
    its subject, its act's text, whether the act cites
    its standing (a date and a source), its tree (or
    ""), its claims (each the raw claim mapping with
    its shape defects), and the entry's own shape
    defects. Judgement lives in the section; this
    reads the grammar."""
    raw_entries: object = data
    if isinstance(data, dict):
        raw_entries = data.get("stand_downs")
    entries: list[dict] = []
    if not isinstance(raw_entries, list):
        return entries
    for raw in raw_entries:
        if not isinstance(raw, dict):
            entries.append(
                {
                    "subject": "",
                    "act": None,
                    "act_cited": False,
                    "tree": "",
                    "claims": [],
                    "defects": ["is not a mapping"],
                }
            )
            continue
        defects: list[str] = []
        subject = str(raw.get("subject") or "")
        if not subject:
            defects.append("names no subject")
        act = raw.get("act")
        if not isinstance(act, str) or not act.strip():
            defects.append(
                "carries no act — the standing-down act "
                "that makes its claims"
            )
            act = None
        raw_claims = raw.get("claims")
        claims: list[dict] = []
        if not isinstance(raw_claims, list) or not raw_claims:
            defects.append("carries no claims")
        else:
            for raw_claim in raw_claims:
                claims.append(
                    {
                        "raw": raw_claim,
                        "defects": _claim_defects(raw_claim),
                    }
                )
        entries.append(
            {
                "subject": subject,
                "act": act,
                "act_cited": bool(act) and _has_citation(act),
                "tree": str(raw.get("tree") or ""),
                "claims": claims,
                "defects": defects,
            }
        )
    return entries
