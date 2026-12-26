from __future__ import annotations


def row_instrument(row: dict) -> str:
    """The token counter named on the row. Empty when the row
    predates the field — those rows are the Muse source the suite
    README named when they were recorded, and the jsonl is not
    backfilled."""
    value = row.get("instrument")
    return value if isinstance(value, str) and value else ""


def instrument_groups(rows: list[dict]) -> list[tuple[str, list[dict]]]:
    """Split rows by instrument, first-seen order. One group when
    every row names the same counter, including all-absent. Two
    counters are never one median (#188 ruling: not silently pooled)."""
    order: list[str] = []
    groups: dict[str, list[dict]] = {}
    for row in rows:
        key = row_instrument(row)
        if key not in groups:
            order.append(key)
            groups[key] = []
        groups[key].append(row)
    return [(key, groups[key]) for key in order]


def instrument_phrase(pairs: list[tuple[str, str]]) -> str:
    """A naming clause for a comparison whose arms do not share one
    recorded counter. Empty when every arm's counter is unrecorded,
    so a Muse-only summary does not grow a label the rows do not
    carry."""
    if not pairs or not any(instrument for _, instrument in pairs):
        return ""
    bits = [f"{arm} {instrument or 'unrecorded'}"
            for arm, instrument in pairs]
    return " Token instruments (not pooled): " + ", ".join(bits) + "."


def row_mechanism(row: dict) -> str:
    """The MCP attach mechanism named on the row. Empty when the
    row carries none — rows recorded before the field existed, and
    rows whose env_mcp is not "verified", name no attach."""
    value = row.get("env_mcp_mechanism")
    return value if isinstance(value, str) and value else ""


def arm_mechanisms(rows: list[dict]) -> list[str]:
    """The distinct attach mechanisms named on a group's verified
    rows, first-seen order."""
    order: list[str] = []
    for row in rows:
        if row.get("env_mcp") != "verified":
            continue
        name = row_mechanism(row)
        if name and name not in order:
            order.append(name)
    return order


def mechanism_phrase(pairs: list[tuple[str, str]]) -> str:
    """A naming clause disclosing the MCP attach mechanisms on
    verified rows (#188 ruling, 2026-12-13: mechanisms are
    disclosed, never silently pooled). Empty when no verified
    row names one, so a summary with no verified rows does not
    grow the label."""
    if not pairs or not any(mechanism for _, mechanism in pairs):
        return ""
    bits = [f"{arm} {mechanism or 'unrecorded'}"
            for arm, mechanism in pairs]
    return (" MCP attach mechanisms (named per row, not pooled): "
            + ", ".join(bits) + ".")


def row_godot(row: dict) -> str:
    """The Godot version named on the row — the host's own
    version string, read from the host at run time (owner's
    ruling, 2026-12-13: the version is a recorded fact, never
    a staging step). Empty when the row predates the field —
    those rows are not backfilled."""
    value = row.get("env_godot")
    return value if isinstance(value, str) and value else ""


def arm_godots(rows: list[dict]) -> list[str]:
    """The distinct Godot versions named on a group's rows,
    first-seen order."""
    order: list[str] = []
    for row in rows:
        name = row_godot(row)
        if name and name not in order:
            order.append(name)
    return order


def godot_phrase(pairs: list[tuple[str, str]]) -> str:
    """A naming clause disclosing the Godot versions a group's
    rows were recorded under (owner's ruling, 2026-12-13:
    versions are facts about the host, disclosed per row,
    never silently pooled). Empty when no row names one, so a
    summary over rows that predate the field does not grow
    the label."""
    if not pairs or not any(godot for _, godot in pairs):
        return ""
    bits = [f"{arm} {godot or 'unrecorded'}"
            for arm, godot in pairs]
    return (" Godot versions (named per row, not pooled): "
            + ", ".join(bits) + ".")
