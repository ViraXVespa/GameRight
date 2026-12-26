from __future__ import annotations
from datetime import date
from pathlib import Path
from ..found import _git
from .rulings_rel import BRIEFING_BUDGET_BYTES, RULINGS_REL, STATUSES, _matches, load_rulings, specificity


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
