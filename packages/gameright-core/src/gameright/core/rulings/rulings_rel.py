from __future__ import annotations
import json
import re
from datetime import date
from fnmatch import fnmatchcase
from pathlib import Path
from ..doclayout import tree_path


RULINGS_REL = "design/rulings.jsonl"


# The briefing budget for the rulings section, in
# rendered bytes: the ranking decides what it holds
# and the overflow is named — there is no count cap.
BRIEFING_BUDGET_BYTES = 6000


STATUSES = ("standing", "proposed", "retired", "superseded")


SURFACE_KINDS = ("issue", "command", "skill")


_DATE_SHAPE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


_GLOB_CHARS = "*?[]"


def _is_date(value: object) -> bool:
    if not isinstance(value, str) or not _DATE_SHAPE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _surface_problem(surface: object) -> str:
    if not isinstance(surface, str) or ":" not in surface:
        return "must be a string of the form <kind>:<name>"
    kind, _, name = surface.partition(":")
    if kind not in SURFACE_KINDS:
        return (
            f"names the kind {kind!r} — the surface kinds are "
            "issue, command and skill"
        )
    if not name.strip():
        return "names an empty surface"
    return ""


def load_rulings(root: Path) -> tuple[list[dict] | None, list[str]]:
    """The tree's ruling records, or (None, problems).

    None means the tree declares no record — a named
    absence the caller serves, not a defect. A declared
    record that cannot be read whole comes back as an
    empty list with every problem named: a ruling set
    is served entire or not at all.
    """
    path = tree_path(root, RULINGS_REL)
    if not path.is_file():
        return None, []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [], [f"{RULINGS_REL} cannot be read as UTF-8 text ({exc})"]
    records: list[dict] = []
    problems: list[str] = []
    seen: dict[str, int] = {}
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        where = f"{RULINGS_REL} line {lineno}"
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as exc:
            problems.append(f"{where}: not a JSON object ({exc})")
            continue
        if not isinstance(raw, dict):
            problems.append(f"{where}: not a JSON object")
            continue
        record = _validate(raw, where, problems)
        if record is None:
            continue
        if record["id"] in seen:
            problems.append(
                f"{where}: the id {record['id']!r} already stands "
                f"at line {seen[record['id']]} — ruling ids are unique"
            )
            continue
        seen[record["id"]] = lineno
        records.append(record)
    by_id = {record["id"]: record for record in records}
    for record in records:
        target = record.get("supersedes")
        if target is not None and target not in by_id:
            problems.append(
                f"ruling {record['id']!r} supersedes {target!r}, "
                "which no record in the set carries"
            )
        if record["status"] == "superseded" and not _successor(
            record, records
        ):
            problems.append(
                f"ruling {record['id']!r} declares itself "
                "superseded, but no record's supersedes names "
                "it — the chain is its stated form"
            )
    if problems:
        return [], problems
    for record in records:
        successor = _successor(record, records)
        if successor is not None and record["status"] in (
            "standing",
            "proposed",
        ):
            record["effective_status"] = "superseded"
            record["superseded_by"] = successor
        else:
            record["effective_status"] = record["status"]
            if record["status"] == "superseded":
                record["superseded_by"] = successor
    return records, []


def _successor(record: dict, records: list[dict]) -> str | None:
    for other in records:
        if other.get("supersedes") == record["id"]:
            return other["id"]
    return None


def _validate(
    raw: dict, where: str, problems: list[str]
) -> dict | None:
    def bad(field: str, why: str) -> None:
        problems.append(f"{where}: the {field} {why}")

    for field in ("id", "text", "author", "source"):
        if not isinstance(raw.get(field), str) or not raw[field].strip():
            bad(field, "must be a non-empty string")
            return None
    if not _is_date(raw.get("recorded")):
        bad("recorded", "must be a date (YYYY-MM-DD)")
        return None
    status = raw.get("status", "standing")
    if status not in STATUSES:
        bad("status", f"must be one of {', '.join(STATUSES)}")
        return None
    paths = raw.get("paths", [])
    if not isinstance(paths, list) or any(
        not isinstance(p, str) or not p.strip() for p in paths
    ):
        bad("paths", "must be a list of path globs")
        return None
    surfaces = raw.get("surfaces", [])
    if not isinstance(surfaces, list):
        bad("surfaces", "must be a list of <kind>:<name> scopes")
        return None
    for surface in surfaces:
        problem = _surface_problem(surface)
        if problem:
            bad("surfaces", f"entry {surface!r} {problem}")
            return None
    if status == "retired" and (
        not isinstance(raw.get("why"), str) or not raw["why"].strip()
    ):
        bad("why", "must stand on a retired ruling — retired "
              "rulings keep their why")
        return None
    for field in ("reviewed", "review_on"):
        if raw.get(field) is not None and not _is_date(raw[field]):
            bad(field, "must be a date (YYYY-MM-DD)")
            return None
    supersedes = raw.get("supersedes")
    if supersedes is not None and (
        not isinstance(supersedes, str) or not supersedes.strip()
    ):
        bad("supersedes", "must name the record it supersedes")
        return None
    return {
        "id": raw["id"],
        "text": raw["text"],
        "author": raw["author"],
        "recorded": raw["recorded"],
        "source": raw["source"],
        "status": status,
        "paths": list(paths),
        "surfaces": list(surfaces),
        "why": raw.get("why", ""),
        "supersedes": supersedes,
        "reviewed": raw.get("reviewed") or raw["recorded"],
        "review_on": raw.get("review_on"),
    }


def specificity(scope: str) -> tuple[int, int]:
    """A scope's specificity: its literal character
    count, then its segment count. The ranking's first
    key — a scope that names more of the work outranks
    one that names less of it."""
    literal = sum(1 for ch in scope if ch not in _GLOB_CHARS)
    return literal, scope.count("/") + 1


def _matches(record: dict, paths: list[str], surfaces: list[str]):
    """The scopes of ``record`` that govern the query,
    or None when it does not govern. An empty query —
    the whole-tree briefing — is governed by every
    standing ruling, matched on its own scopes."""
    if not paths and not surfaces:
        return list(record["paths"]) + list(record["surfaces"])
    matched = [
        glob
        for glob in record["paths"]
        if any(fnmatchcase(path, glob) for path in paths)
    ]
    matched += [s for s in record["surfaces"] if s in surfaces]
    return matched or None
