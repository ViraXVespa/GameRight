"""The friction scrape's pending read (issue
#639): one read of the pool and the ledger,
over the parses in ``statusfriction``.

The read is both scrape paths' worklist — the
append hook fires on its fire set, the cadence
run starts from its pending set — and the
hook's fired record rides it: with
``record_fired`` a sound read writes the fired
set back with this run's fire headings added.
The hook's real runs pass it; its dry runs
never do, so a dry run consumes no detection.
A failed read writes nothing.

The output's line shapes are a contract the
hook reads by: a ``Friction fire:`` line names
exactly one fired entry's heading, and nothing
else may carry that prefix — the fired-set
record the ``record_fired`` write leaves rides
its own ``Friction fired set:`` line, at every
fire count including zero. A summary under the
entry prefix reads to the hook as an entry:
before issue #775 the record line did exactly
that, and the hook woke the desk on the
sentence fifty times in an afternoon while its
own check read fire=0 in the same invocation.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from . import statusfriction as friction
from .found import Found
from .statuspacket import _iso


def compute_section(
    pool_path: Path,
    state_path: Path,
    fired_path: Path | None,
    *,
    now: datetime | None = None,
) -> dict:
    """The pending read over the live files. A
    missing pool, an unreadable file, or a
    shapeless pool/fired file leaves the
    section unverified or defective with the
    problem named; a missing state or fired
    file reads as its empty set (nothing
    consumed, nothing fired — the files are
    created by their first write, so absence
    is a state, not a gap)."""
    moment = now if now is not None else datetime.now(timezone.utc)
    section: dict = {
        "state": "sound",
        "pool": str(pool_path),
        "state_file": str(state_path),
        "entries": [],
        "consumed": set(),
        "pending": [],
        "fired": [],
        "fire": [],
        "problem": "",
        "provenance": friction.PROVENANCE.format(
            pool=str(pool_path), state=str(state_path), at=_iso(moment)
        ),
    }
    if not pool_path.is_file():
        section["state"] = "unverified"
        section["problem"] = "the pool path is not a file"
        return section
    try:
        pool_text = pool_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        section["state"] = "unverified"
        section["problem"] = "the pool cannot be read as UTF-8 text"
        return section
    entries = friction.parse_pool(pool_text)
    if not entries:
        section["state"] = "defective"
        section["problem"] = (
            "the pool carries no entries in the pool's shape "
            "(### headings under an ## Entries section) — the "
            "format has drifted, or this is not the pool; the "
            "run cannot report a pending set it cannot parse"
        )
        return section
    section["entries"] = entries
    if state_path.is_file():
        try:
            state_text = state_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            section["state"] = "unverified"
            section["problem"] = (
                "the consumed-set file cannot be read as UTF-8 text"
            )
            return section
        section["consumed"] = friction.parse_consumed(
            state_text, [e["heading"] for e in entries]
        )
    section["pending"] = friction.pending_entries(
        entries, section["consumed"]
    )
    if fired_path is not None:
        if fired_path.is_file():
            try:
                fired_text = fired_path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError):
                section["state"] = "unverified"
                section["problem"] = (
                    "the fired-set file cannot be read as UTF-8 text"
                )
                return section
            fired = friction.parse_fired(fired_text)
            if fired is None:
                section["state"] = "unverified"
                section["problem"] = (
                    "the fired-set file is not the fired set's "
                    "shape (a JSON list of headings)"
                )
                return section
            section["fired"] = fired
        fired_set = set(section["fired"])
        section["fire"] = [
            e for e in section["pending"] if e["heading"] not in fired_set
        ]
    return section


def section_lines(section: dict) -> list[str]:
    """The pending read's printable lines."""
    lines: list[str] = []
    if section["state"] != "sound":
        lines.append(
            f"Friction scrape: {section['problem']} "
            f"({section['pool']})."
        )
        return lines
    for entry in section["pending"]:
        lines.append(f"Friction pending: {entry['heading']}")
    for entry in section["fire"]:
        lines.append(f"Friction fire: {entry['heading']}")
    counts = (
        f"{len(section['entries'])} entries: "
        f"{len(section['consumed'])} consumed, "
        f"{len(section['pending'])} pending"
    )
    if section["fire"] or section["fired"]:
        counts += f", {len(section['fire'])} to fire"
    if section["pending"]:
        lines.append(
            f"Friction scrape: the pool stands at {counts} — "
            "every pending entry above is work no scrape has "
            "dispositioned, on either path."
        )
    else:
        lines.append(
            f"Friction scrape: the pool stands at {counts} — "
            "no entry waits on either path."
        )
    return lines


def run_pending(
    pool_path: Path,
    state_path: Path,
    fired_path: Path | None,
    *,
    record_fired: bool = False,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for the pending read.
    With ``record_fired`` and a fired path, a
    sound read also writes the fired set back
    with this run's fire headings added. A
    failed read writes nothing."""
    section = compute_section(pool_path, state_path, fired_path, now=now)
    lines = [
        f"friction scrape over {section['pool']} "
        f"({len(section['entries'])} entries, "
        f"{len(section['pending'])} pending)"
    ]
    lines.extend(section_lines(section))
    if record_fired and fired_path is not None:
        if section["state"] == "sound":
            fired = list(section["fired"])
            for entry in section["fire"]:
                if entry["heading"] not in fired:
                    fired.append(entry["heading"])
            fired_path.parent.mkdir(parents=True, exist_ok=True)
            fired_path.write_text(
                json.dumps(fired, indent=2) + "\n", encoding="utf-8"
            )
            lines.append(
                f"Friction fired set: the fired set at "
                f"{fired_path} now carries {len(fired)} "
                "heading(s); the entries fired on above stand "
                "fired until a scrape consumes them or the "
                "cadence backstop takes them."
            )
        else:
            lines.append(
                "Friction fired set: the read did not stand, "
                "so the fired set was not touched."
            )
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "state": section["state"],
        "entries": len(section["entries"]),
        "consumed": len(section["consumed"]),
        "pending": len(section["pending"]),
        "fire": len(section["fire"]),
        "pool": section["pool"],
    }
    return Found(lines=lines, status=status, fields=fields), section
