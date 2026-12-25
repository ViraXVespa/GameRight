from __future__ import annotations
import re


STATES = ("WAITING", "RELEASED", "PARKED")


REGISTRY_REL = "gates.md"


_HEADING_RE = re.compile(r"^##\s+(G-[A-Za-z0-9-]+)\s*·\s*(.+?)\s*$")


_FIELD_RE = re.compile(r"^-\s+\*\*(.+?):\*\*\s*(.*)$")


_STATE_WORD_RE = re.compile(r"^[^A-Za-z]*([A-Za-z]+)")


_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


_SOURCE_RE = re.compile(r"https?://\S+|#\d+|\b[0-9a-f]{7,40}\b")


def _has_citation(text: str) -> bool:
    """A releasing event's citation on a State line: a
    date, and a source — a URL, an issue or PR reference
    (``#110``, ``DD #998``), or a commit sha. Either
    half alone is not a citation: a date with no source
    cannot be followed, and a source with no date does
    not say when the gate released."""
    return bool(_DATE_RE.search(text)) and bool(_SOURCE_RE.search(text))


def parse_registry(text: str) -> list[dict]:
    """The registry's gate entries, in file order. Each
    entry: its id, its title, the fields it carries
    (``held_work`` / ``gate`` / ``state`` — the field's
    text, or None when the entry does not carry it —
    plus the optional ``releases_on``, ``override`` and
    ``scope`` fields), the state word its State line opens with
    (upper-cased, or "" when it opens with none),
    whether its State line cites a releasing event,
    whether an override it carries cites the Author's
    word, and its shape defects. Judgement lives in the
    verdict below; this reads the grammar the registry
    is written in."""
    entries: list[dict] = []
    current: dict | None = None
    last_key: str | None = None
    for line in text.splitlines():
        heading = _HEADING_RE.match(line)
        if heading:
            current = {
                "id": heading.group(1),
                "title": heading.group(2),
                "held_work": None,
                "gate": None,
                "state": None,
                "releases_on": None,
                "override": None,
                "scope": None,
            }
            entries.append(current)
            last_key = None
            continue
        if line.startswith("## "):
            current = None
            last_key = None
            continue
        if current is None:
            continue
        field = _FIELD_RE.match(line)
        if not field:
            # A wrapped field bullet's continuation line,
            # directly under the bullet, belongs to the
            # field — the registry is hand-kept markdown,
            # and a long State line wraps like any other.
            stripped = line.strip()
            if stripped and last_key:
                current[last_key] = (
                    f"{current[last_key]} {stripped}"
                ).strip()
            else:
                last_key = None
            continue
        label, rest = field.group(1).strip(), field.group(2).strip()
        if label == "Held work":
            current["held_work"] = rest
            last_key = "held_work"
        elif label == "Gate" or label.startswith("Gates"):
            current["gate"] = rest
            last_key = "gate"
        elif label == "Releases on":
            current["releases_on"] = rest
            last_key = "releases_on"
        elif label == "State":
            current["state"] = rest
            last_key = "state"
        elif label == "Override":
            current["override"] = rest
            last_key = "override"
        elif label == "Scope":
            current["scope"] = rest
            last_key = "scope"
        else:
            last_key = None
    seen: set[str] = set()
    for entry in entries:
        defects: list[str] = []
        if entry["id"] in seen:
            defects.append(
                f"gate id {entry['id']} is carried by two entries — "
                "one id must name one gate, or the board cannot be "
                "consulted by id"
            )
        seen.add(entry["id"])
        if not entry["held_work"]:
            defects.append("carries no Held work field")
        if not entry["gate"]:
            defects.append("carries no Gate field")
        if entry["state"] is None:
            defects.append("carries no State field")
        entry["defects"] = defects
        word = _STATE_WORD_RE.match(entry["state"] or "")
        entry["state_word"] = word.group(1).upper() if word else ""
        entry["cited"] = bool(entry["state"]) and _has_citation(
            entry["state"]
        )
        entry["override_cited"] = bool(
            entry["override"]
        ) and _has_citation(entry["override"])
    return entries
