"""Rulings: a decision recorded once, served to every
agent the files it governs (issue #743).

Prior art is Atlas ADE (MIT; thanked in docs/credits.md):
a ruling there is a record carrying path globs, text,
author, date, a review date and a supersession chain,
and the hook's briefing prints the governing rulings
before the first edit of a file, ranked most-specific
glob first, newest first within a tie. That ranking is
the one straight borrow here — specificity-then-recency
is the correct order for governing text, and ADE proved
it in service. The rest of the shape is this tree's
improvement on the form ADE's scars argue for:

- **Lifecycle, stated.** A record stands in
  ``design/rulings.jsonl``, one JSON object per line,
  carrying its text, its author, the date it was
  recorded and the source it was recorded at (an
  issue, a chat, a record — the house's citation
  practice), and a status: ``standing``, ``proposed``,
  ``retired`` or ``superseded``. A proposed ruling
  governs nothing until it is stood; a retired ruling
  must carry its ``why``; supersession is a chain —
  a record names the record it ``supersedes``, and
  the superseded record's successor is derived from
  the chain, never restated by hand.
- **Scope is paths AND surfaces.** A record scopes by
  path globs and by surface — ``issue:<n>``,
  ``command:<words>``, ``skill:<name>`` — so a ruling
  about a command or a skill reaches the agent working
  that surface, not only the agent editing a file.
- **Delivery is the orientation bundle.** ``status
  orient`` gains the rulings section (statusorient
  serves it): the standing rulings governing the
  briefing's point of work — the paths and surfaces
  the caller names with ``--path`` / ``--surface``,
  or the whole tree when it names none — ranked by
  the borrowed rule. There is no fixed count cap: a
  briefing budget in bytes, the ranking deciding what
  it holds, and the overflow **named by id**, never
  silently cut.
- **Review is triggered by movement.** A ruling is
  due for review when its governed files have moved
  since it was last reviewed (read from the tree's
  own git history at the run) or when a review date
  it carries has passed — not on a fixed calendar
  alone. Where git cannot be read the movement read
  is named unavailable; it is never dressed as "no
  movement".

A declared record that cannot be read is a defect on
the run's face, in the orientation family's
discipline: problems are named in plain words, and a
malformed record is never silently dropped from the
set it governs.

MCP classification: the bundle that serves rulings
(``status orient``) is a **read**; this module reads
the record and the tree's git history, and writes
nothing.
"""
from __future__ import annotations

import json
import re
from datetime import date
from fnmatch import fnmatchcase
from pathlib import Path

from .found import _git
from .doclayout import tree_path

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


# ---------------------------------------------------------------------------
# scope, ranking, the briefing.
# ---------------------------------------------------------------------------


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


def governing(
    records: list[dict], paths: list[str], surfaces: list[str]
) -> list[dict]:
    """The standing rulings governing the query, ranked
    by ADE's rule: most specific scope first, newest
    first within a tie, id order to settle the rest —
    deterministic on every run."""
    ranked = []
    for record in records:
        if record["effective_status"] != "standing":
            continue
        matched = _matches(record, paths, surfaces)
        if matched is None:
            continue
        best = max(specificity(scope) for scope in matched)
        ranked.append((best, record, matched))
    ranked.sort(key=lambda item: item[1]["id"])
    ranked.sort(key=lambda item: item[1]["recorded"], reverse=True)
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [
        {**record, "matched": matched}
        for _best, record, matched in ranked
    ]


def ruling_line(record: dict) -> str:
    """One ruling's briefing line: the text, and the
    stated form it stands on."""
    return (
        f"- [{record['id']}] {record['text']} "
        f"({record['author']}, {record['recorded']}; "
        f"source: {record['source']})"
    )


def brief(
    ranked: list[dict], budget: int = BRIEFING_BUDGET_BYTES
) -> tuple[list[dict], list[str]]:
    """Split the ranked governing set at the briefing
    budget: the served prefix (always at least the top
    ruling — a briefing never comes back empty over a
    non-empty governing set) and the overflow's ids,
    named so the cut is never silent."""
    served: list[dict] = []
    spent = 0
    for record in ranked:
        cost = len(ruling_line(record).encode("utf-8")) + 1
        if served and spent + cost > budget:
            break
        served.append(record)
        spent += cost
    overflow = [r["id"] for r in ranked[len(served):]]
    return served, overflow


# ---------------------------------------------------------------------------
# review by movement.
# ---------------------------------------------------------------------------


def _moved_since(root: Path, record: dict) -> str | None:
    """The newest commit date touching the record's
    governed paths after its last review, or None when
    nothing moved (or movement cannot be read)."""
    code, out, _err = _git(
        root,
        "log",
        "-1",
        "--format=%cs",
        "--",
        *record["paths"],
        timeout=30,
    )
    if code != 0:
        return None
    newest = out.strip()
    if newest and newest > record["reviewed"]:
        return newest
    return None


def review_due(
    root: Path, records: list[dict], today: str
) -> tuple[list[dict], bool]:
    """The standing rulings due for review, and whether
    the movement read stood. A ruling is due when its
    governed files moved since its last review, or
    when a review date it carries has passed."""
    due: list[dict] = []
    movement_read = True
    for record in records:
        if record["effective_status"] != "standing":
            continue
        if record["review_on"] and record["review_on"] <= today:
            due.append(
                {
                    "id": record["id"],
                    "reason": (
                        f"its review date {record['review_on']} "
                        "has passed"
                    ),
                }
            )
            continue
        if not record["paths"]:
            continue
        code, _out, _err = _git(
            root, "rev-parse", "--git-dir", timeout=30
        )
        if code != 0:
            movement_read = False
            continue
        moved = _moved_since(root, record)
        if moved:
            due.append(
                {
                    "id": record["id"],
                    "reason": (
                        f"governed files moved on {moved}, "
                        f"after its last review "
                        f"({record['reviewed']})"
                    ),
                }
            )
    return due, movement_read


# ---------------------------------------------------------------------------
# the orientation section.
# ---------------------------------------------------------------------------


def rulings_section(
    root: Path,
    paths: list[str] | tuple[str, ...] = (),
    surfaces: list[str] | tuple[str, ...] = (),
    today: str | None = None,
) -> dict:
    records, problems = load_rulings(root)
    if records is None:
        return {"state": "undeclared", "source": RULINGS_REL}
    if problems:
        return {
            "state": "unreadable",
            "source": RULINGS_REL,
            "problems": problems,
        }
    today = today or date.today().isoformat()
    counts = {status: 0 for status in STATUSES}
    for record in records:
        counts[record["effective_status"]] += 1
    ranked = governing(records, list(paths), list(surfaces))
    served, overflow = brief(ranked)
    due, movement_read = review_due(root, records, today)
    return {
        "state": "read",
        "source": RULINGS_REL,
        "counts": counts,
        "query": {"paths": list(paths), "surfaces": list(surfaces)},
        "governing": ranked,
        "served": [r["id"] for r in served],
        "overflow": overflow,
        "budget_bytes": BRIEFING_BUDGET_BYTES,
        "review_due": due,
        "movement": "checked" if movement_read else "unavailable",
    }
