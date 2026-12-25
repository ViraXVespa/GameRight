from __future__ import annotations
from .maps import DoorMap, _DOOR_PREFIX, parse_record


def _join_bucket(
    slug: str, door_map: DoorMap
) -> tuple[str, str]:
    """(bucket, key) for a derived row slug, judged
    against the map: its first joined door, the declared
    doorless class, or unaddressed when the join has not
    decided the row."""
    doors = door_map.doors_for_row(slug)
    if doors:
        return "door", doors[0]
    if slug in door_map.doorless:
        return "exception", "doorless"
    return "unaddressed", ""


def issue_bucket(
    body: str, door_map: DoorMap
) -> tuple[str, str, tuple[str, str] | None]:
    """(bucket, key, miss) for one issue: its body's
    derivation record, judged against the map. A miss is
    (kind, name) — the record named a row or a door the
    map does not declare; the line itself stands
    unaddressed."""
    record = parse_record(body or "")
    if record is None:
        return "unaddressed", "", None
    kind, value = record
    if kind == "row":
        if door_map.rows is None:
            return "unaddressed", "", None
        if value not in door_map.row_slugs:
            return "unaddressed", "", ("row", value)
        bucket, key = _join_bucket(value, door_map)
        return bucket, key, None
    reason = value
    if reason.startswith(_DOOR_PREFIX) and len(reason) > len(_DOOR_PREFIX):
        name = reason[len(_DOOR_PREFIX):]
        if name in door_map.doors:
            return "door", name, None
        return "unaddressed", "", ("door", name)
    return "exception", reason, None


def pr_bucket(
    files: list[str], door_map: DoorMap
) -> tuple[str, str]:
    """(bucket, key) for one PR: the measured witness of
    its files — the majority row's joined door; where no
    file maps to a row, the door whose own doc the PR
    amended; otherwise unaddressed."""
    if door_map.rows is not None:
        votes: dict[str, int] = {}
        for path in files:
            for row in door_map.rows:
                if row.owns(path):
                    votes[row.slug] = votes.get(row.slug, 0) + 1
        if votes:
            ranked = sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))
            return _join_bucket(ranked[0][0], door_map)
    touched = sorted(
        name for name, spec in door_map.doors.items()
        if spec["file"] and spec["file"] in files
    )
    if touched:
        return "door", touched[0]
    return "unaddressed", ""
