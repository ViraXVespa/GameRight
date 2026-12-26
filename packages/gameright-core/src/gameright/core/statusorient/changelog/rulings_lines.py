from __future__ import annotations
from ...rulings import ruling_line, rulings_section


def _rulings_lines(section: dict) -> list[str]:
    if section["state"] == "undeclared":
        return [
            "rulings: no design/rulings.jsonl stands in this "
            "tree — no decision record is served, and none "
            "is invented."
        ]
    if section["state"] == "unreadable":
        lines = ["rulings: the declared record could not be read:"]
        lines.extend(f"- {p}" for p in section["problems"])
        return lines
    counts = section["counts"]
    query = section["query"]
    if query["paths"] or query["surfaces"]:
        scope = ", ".join(query["paths"] + query["surfaces"])
        head = (
            f"rulings: {len(section['governing'])} standing "
            f"ruling(s) govern {scope} "
            f"({section['source']}), ranked most specific "
            "first, newest within a tie:"
        )
    else:
        head = (
            f"rulings: {len(section['governing'])} standing "
            f"ruling(s) govern this tree "
            f"({section['source']}), ranked most specific "
            "first, newest within a tie:"
        )
    lines = [head]
    by_id = {r["id"]: r for r in section["governing"]}
    lines.extend(ruling_line(by_id[i]) for i in section["served"])
    if section["overflow"]:
        lines.append(
            f"  {len(section['overflow'])} more standing "
            f"ruling(s) stand beyond the briefing budget of "
            f"{section['budget_bytes']} bytes, named, never "
            f"silently cut: {', '.join(section['overflow'])} — "
            "narrow the point of work with --path / --surface "
            "to bring them into the briefing."
        )
    standing_elsewhere = counts["standing"] - len(section["governing"])
    if standing_elsewhere > 0:
        lines.append(
            f"  {standing_elsewhere} standing ruling(s) govern "
            "other paths and surfaces, not this point of work."
        )
    if counts["proposed"]:
        lines.append(
            f"  {counts['proposed']} proposed ruling(s) govern "
            "nothing until they are stood."
        )
    if counts["retired"] or counts["superseded"]:
        lines.append(
            f"  the record also carries {counts['retired']} "
            f"retired and {counts['superseded']} superseded "
            "ruling(s); they govern nothing, and their why "
            "and chains stand in the record."
        )
    for due in section["review_due"]:
        lines.append(
            f"  review due: [{due['id']}] — {due['reason']}."
        )
    if section["movement"] == "unavailable" and any(
        r["paths"] for r in section["governing"]
    ):
        lines.append(
            "  the movement read behind review stands "
            "unavailable (no git history could be read), so "
            "no ruling is cleared of review by movement — "
            "the absence is named, not read as stillness."
        )
    return lines
