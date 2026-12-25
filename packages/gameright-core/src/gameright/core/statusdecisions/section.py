from __future__ import annotations
from datetime import datetime, timedelta, timezone
from pathlib import Path
from ..found import Found, _gh_json, _root, github_stand_down
from ..statuspacket import _iso, _parse_ts
from .register import parse_register
from .resolve import resolve_decided, resolve_open


CHECK_PROVENANCE = (
    "the decisions register read from {path} at {at}; "
    "every citation resolved against its cited source "
    "in this run where the source is one this check "
    "can read — the register is verified, never edited"
)


CARD_PROVENANCE = (
    "the register read from {path} at {at}, and the "
    "issue read through gh in this run"
)


def compute_section(
    register: dict, register_path: str, moment: datetime, root: Path
) -> dict:
    """Resolve every entry of a parsed register and
    build its section: Decided entries' citations
    first, then Open entries against the record the
    resolutions leave standing. The state is
    defective on any defect, unverified on any
    unverifiable entry, sound otherwise — except an
    empty register, which is defective: a register
    file this grammar reads no entries from has
    drifted from the grammar, and an empty universe
    is never passed over (the family's founding
    refusal, #64)."""
    entries = register["entries"]
    for entry in entries:
        if entry["section"] == "decided":
            resolve_decided(entry, register, root)
    decided = [e for e in entries if e["section"] == "decided"]
    for entry in entries:
        if entry["section"] == "open":
            resolve_open(entry, register, decided, root)
    defects = sum(len(e["defects"]) for e in entries)
    if not entries:
        defects += 1
    unverified = sum(1 for e in entries if e.get("unverifiable"))
    cited = sum(
        1 for e in decided if e.get("citation") and not e["defects"]
    )
    counts = {
        "entries": len(entries),
        "decided": len(decided),
        "open": len(entries) - len(decided),
        "cited": cited,
        "defects": defects,
        "unverified": unverified,
    }
    if defects:
        state = "defective"
    elif unverified:
        state = "unverified"
    else:
        state = "sound"
    return {
        "state": state,
        "register": register_path,
        "provenance": CHECK_PROVENANCE.format(
            path=register_path, at=_iso(moment)
        ),
        "counts": counts,
        "entries": entries,
        "problem": "",
    }


def unverified_section(
    register_path: str, problem: str, moment: datetime
) -> dict:
    """The section for a register that could not be
    read at all: unverified, the problem named."""
    return {
        "state": "unverified",
        "register": register_path,
        "provenance": CHECK_PROVENANCE.format(
            path=register_path, at=_iso(moment)
        ),
        "counts": {
            "entries": 0,
            "decided": 0,
            "open": 0,
            "cited": 0,
            "defects": 0,
            "unverified": 0,
        },
        "entries": [],
        "problem": problem,
    }


def _entry_lines(entry: dict) -> list[str]:
    lines = [f"Decisions check: {entry['name']}"]
    if entry["section"] == "decided" and entry.get("citation"):
        if entry["citation"] == "pointer":
            lines.append(
                "Decisions check: cited — its pointer resolved "
                f"in this run: {entry.get('citation_raw', '')}."
            )
        else:
            lines.append(
                "Decisions check: cited in the register — the "
                "date and the ruling's verbatim stand on the "
                "entry; the register is the record of chat "
                "rulings, and no source outside it was fetched "
                "for it."
            )
    if entry.get("unverifiable"):
        lines.append(
            f"Decisions check: UNVERIFIED — {entry['unverifiable']}."
        )
    for defect in entry["defects"]:
        lines.append(
            f"Decisions check: DEFECT {defect['kind']} — "
            f"{defect['detail']}."
        )
    for note in entry["notes"]:
        lines.append(
            f"Decisions check: note ({note['kind']}) — "
            f"{note['detail']}."
        )
    return lines


def section_lines(section: dict) -> list[str]:
    counts = section["counts"]
    lines: list[str] = []
    if section["problem"]:
        lines.append(
            f"Decisions check: the register at "
            f"{section['register']} could not be read — "
            f"{section['problem']} — so the register is "
            "unverified: a register this check did not read "
            "is never passed over, and no deck may be built "
            "from it on this run's word."
        )
        return lines
    if not section["entries"]:
        lines.append(
            f"Decisions check: the register at "
            f"{section['register']} carries no entries in "
            "the register's shape (## Open / ## Decided "
            "sections; entries as bullets, numbered lines, "
            "or lines opening DECIDED) — the format has "
            "drifted, or this is not the register; the check "
            "cannot report a record it cannot parse."
        )
    for kind, heading in (
        ("decided", "Decided entries:"),
        ("open", "Open entries:"),
    ):
        group = [e for e in section["entries"] if e["section"] == kind]
        if not group:
            continue
        lines.append(f"Decisions check: {heading}")
        for entry in group:
            lines.extend(_entry_lines(entry))
    if section["state"] == "sound":
        lines.append(
            f"Decisions check: the register stands — "
            f"{counts['decided']} decided entries, every one "
            f"cited; {counts['open']} open entries, none of "
            "them decided on the record this run could read."
        )
    elif section["state"] == "unverified":
        lines.append(
            f"Decisions check: {counts['unverified']} of "
            f"{counts['entries']} entries rest on a source "
            "this run could not read — the register is "
            "unverified, and an entry whose citation does "
            "not resolve is neither passed nor taken as "
            "decided."
        )
    else:
        lines.append(
            "Decisions check: the defects above stand in "
            "the register — a deck built from it as it "
            "stands would present decided items as open, "
            "or decided claims no one can follow to their "
            "ruling."
        )
    return lines


def run_decisions_check(
    register_path: Path,
    *,
    now: datetime | None = None,
    root: Path | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over one
    register file. A register that is not a file, or
    cannot be read as UTF-8 text, is ``unverified``
    with the problem named — never an empty pass.
    ``file:`` citations resolve against ``root`` (the
    tree that holds the register, by default).
    Nothing is written; the run fails on any state
    but sound."""
    moment = now if now is not None else datetime.now(timezone.utc)
    tree = root if root is not None else register_path.parent
    register = str(register_path)
    if not register_path.is_file():
        section = unverified_section(
            register, "the path is not a file", moment
        )
    else:
        try:
            text = register_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            section = unverified_section(
                register,
                "the file cannot be read as UTF-8 text",
                moment,
            )
        else:
            section = compute_section(
                parse_register(text), register, moment, tree
            )
    counts = section["counts"]
    lines = [
        f"decisions check over {section['register']} "
        f"({counts['entries']} entries: {counts['decided']} "
        f"decided, {counts['cited']} cited, {counts['open']} "
        f"open, {counts['defects']} defect(s), "
        f"{counts['unverified']} unverified)",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "state": section["state"],
        "entries": counts["entries"],
        "decided": counts["decided"],
        "cited": counts["cited"],
        "open": counts["open"],
        "defects": counts["defects"],
        "unverified": counts["unverified"],
        "register": section["register"],
    }
    return Found(lines=lines, status=status, fields=fields), section
