from __future__ import annotations
from .patterns import REGISTRY_STATES, _COMMENT_URL_RE, _DATE_SHAPE_RE, _FIELD_RE, _FILE_CITE_RE, _GATE_PAIR_RE, _HEADING_RE, _ISSUE_URL_RE, _PULL_URL_RE, _TITLE_RE


def parse_citation(raw: str) -> dict | None:
    """A citation in a resolvable form, or None. The
    forms: a GitHub issue/PR comment URL, a GitHub
    issue or PR URL (the body is the source), or a
    ``file:`` citation — a path in the watching tree,
    with an optional ``#L<a>`` / ``#L<a>-L<b>`` span."""
    text = raw.strip()
    match = _COMMENT_URL_RE.match(text)
    if match:
        return {
            "kind": "comment",
            "owner": match.group(1),
            "repo": match.group(2),
            "comment": match.group(4),
            "raw": text,
        }
    match = _ISSUE_URL_RE.match(text)
    if match:
        return {
            "kind": "issue",
            "owner": match.group(1),
            "repo": match.group(2),
            "number": match.group(3),
            "raw": text,
        }
    match = _PULL_URL_RE.match(text)
    if match:
        return {
            "kind": "pull",
            "owner": match.group(1),
            "repo": match.group(2),
            "number": match.group(3),
            "raw": text,
        }
    match = _FILE_CITE_RE.match(text)
    if match:
        return {
            "kind": "file",
            "path": match.group(1),
            "span": (
                int(match.group(2)),
                int(match.group(3) or match.group(2)),
            )
            if match.group(2)
            else None,
            "raw": text,
        }
    return None


def parse_entry(name: str, text: str) -> dict:
    """One dispatch entry, in the store's grammar.
    Judgement about sources and the registry lives in
    the run below; this reads the shape: the title,
    the Authority field (a citation, or the own-
    direction form), the verbatim blockquote under it,
    Target, Date, the Gates field's (id, state) pairs,
    the Scope section's prose, and the shape defects
    the entry carries on its face."""
    entry: dict = {
        "name": name,
        "title": "",
        "authority": None,
        "own_direction": False,
        "quote": None,
        "target": None,
        "date": None,
        "gates": [],
        "gates_raw": None,
        "scope": None,
        "defects": [],
    }
    lines = text.splitlines()
    fields: dict[str, str] = {}
    last_key: str | None = None
    quote_lines: list[str] = []
    quote_done = False
    scope_lines: list[str] = []
    in_scope = False
    for line in lines:
        if not entry["title"]:
            title = _TITLE_RE.match(line)
            if title and not line.startswith("##"):
                entry["title"] = title.group(1)
                continue
        heading = _HEADING_RE.match(line)
        if heading:
            in_scope = "scope" in heading.group(1).lower()
            last_key = None
            continue
        if in_scope:
            scope_lines.append(line)
            continue
        if line.startswith(">"):
            if not quote_done:
                content = line[1:]
                if content.startswith(" "):
                    content = content[1:]
                quote_lines.append(content)
            last_key = None
            continue
        if quote_lines:
            quote_done = True
        field = _FIELD_RE.match(line)
        if field:
            label, rest = field.group(1).strip(), field.group(2).strip()
            key = label.lower()
            fields[key] = rest
            last_key = key
            continue
        stripped = line.strip()
        if stripped and last_key:
            fields[last_key] = f"{fields[last_key]} {stripped}".strip()
        else:
            last_key = None
    if quote_lines:
        while quote_lines and not quote_lines[-1].strip():
            quote_lines.pop()
        entry["quote"] = "\n".join(quote_lines)
    scope = "\n".join(scope_lines).strip()
    entry["scope"] = scope or None

    defects: list[str] = []
    if not entry["title"]:
        defects.append("carries no title (a `# …` heading)")
    authority = fields.get("authority")
    if authority is None:
        defects.append("carries no Authority field")
    elif authority.strip().lower().startswith("none"):
        entry["own_direction"] = True
        if entry["quote"]:
            defects.append(
                "carries a verbatim quote under an Authority of "
                "none — a quote stands under a citation or not "
                "at all"
            )
    else:
        entry["authority"] = authority.strip()
    entry["target"] = fields.get("target") or None
    if not entry["target"]:
        defects.append("carries no Target field")
    entry["date"] = fields.get("date") or None
    if not entry["date"]:
        defects.append("carries no Date field")
    elif not _DATE_SHAPE_RE.match(entry["date"].strip()):
        defects.append(
            f"its Date field reads {entry['date']!r}, "
            "not a YYYY-MM-DD date"
        )
    else:
        entry["date"] = entry["date"].strip()
    gates_raw = fields.get("gates")
    entry["gates_raw"] = gates_raw
    if gates_raw is None:
        defects.append("carries no Gates field")
    elif gates_raw.strip().lower() != "none":
        pairs = _GATE_PAIR_RE.findall(gates_raw)
        if not pairs:
            defects.append(
                "its Gates field names no gate in the "
                "G-N STATE shape (or the word none)"
            )
        for gate_id, word in pairs:
            state = word.upper()
            if state not in REGISTRY_STATES:
                defects.append(
                    f"records gate {gate_id} in state "
                    f"{word!r}, which is not in the registry's "
                    "vocabulary (WAITING, RELEASED, PARKED)"
                )
            entry["gates"].append({"id": gate_id, "state": state})
    if not entry["scope"]:
        defects.append(
            "carries no Scope section — the gloss field: "
            "main's words for the work, under their own "
            "heading, labelled as main's"
        )
    entry["defects"] = [
        {"kind": "malformed", "detail": detail} for detail in defects
    ]
    return entry
