from __future__ import annotations
import json
from pathlib import Path
from ..cases import CASE_ORIGINS, PROVE_CASES_FILE, Case
from ..ruleset import FAILURE_CLASSES
from gameright.core.doclayout import tree_path
from .case import CASE_MARKS, CASE_VERDICTS, LedgerRow, PROVE_LEDGER_FILE, _ROW_KEYS


def append_rows(root: Path, rows: list[LedgerRow]) -> str:
    """Append rows to the tree's ledger; '' or a plain-words
    problem. The ledger is created on first append."""
    if not rows:
        return ""
    path = tree_path(root, PROVE_LEDGER_FILE)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            for row in rows:
                record = {key: getattr(row, key) for key in _ROW_KEYS}
                record["classes"] = row.classes
                record["origin"] = row.origin
                record["mark"] = row.mark
                record["address"] = row.address
                handle.write(json.dumps(record, sort_keys=True) + "\n")
    except OSError as exc:
        return (
            f"the verdict ledger ({PROVE_LEDGER_FILE}) cannot "
            f"be written: {exc.strerror or exc}"
        )
    return ""


def read_ledger(root: Path) -> tuple[list[LedgerRow] | None, str]:
    """(rows, problem): the ledger's rows in append order.
    rows is None when the tree carries no ledger — no case
    has ever been recorded there. A present but malformed
    ledger gives a plain-words problem naming the line: the
    ledger is machine-written, so a line the reader cannot
    use means the record itself is damaged, and reading a
    partial ledger would judge cases against verdicts that
    may not be the latest."""
    path = tree_path(root, PROVE_LEDGER_FILE)
    if not path.exists():
        return None, ""
    if not path.is_file():
        return None, f"{PROVE_LEDGER_FILE} is a directory, not a file"
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        detail = exc.strerror if isinstance(exc, OSError) else "not UTF-8 text"
        return None, f"{PROVE_LEDGER_FILE} cannot be read: {detail}"
    rows: list[LedgerRow] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except ValueError:
            return None, (
                f"{PROVE_LEDGER_FILE} line {number} is not a "
                "ledger row (not JSON) — the ledger is "
                "machine-written; repair or remove the line "
                "before its verdicts can be read"
            )
        if not isinstance(record, dict) or any(
            not isinstance(record.get(key), str) for key in _ROW_KEYS
        ):
            return None, (
                f"{PROVE_LEDGER_FILE} line {number} is not a "
                "ledger row (a row names case, verdict, "
                "fingerprint, judge, the judging install, the "
                "instant and a detail line) — the ledger is "
                "machine-written; repair or remove the line "
                "before its verdicts can be read"
            )
        if record["verdict"] not in CASE_VERDICTS:
            return None, (
                f"{PROVE_LEDGER_FILE} line {number} names "
                f"verdict {record['verdict']!r}, which is not "
                f"a case verdict ({', '.join(CASE_VERDICTS)})"
            )
        classes = record.get("classes", "")
        origin = record.get("origin", "declared")
        mark = record.get("mark", "")
        address = record.get("address", "")
        if (
            not isinstance(classes, str)
            or not isinstance(origin, str)
            or origin not in CASE_ORIGINS
            or not isinstance(mark, str)
            or (mark and mark not in CASE_MARKS)
            or not isinstance(address, str)
            or any(
                part.strip() not in FAILURE_CLASSES
                for part in classes.split(",")
                if part.strip()
            )
        ):
            return None, (
                f"{PROVE_LEDGER_FILE} line {number} carries "
                f"a classes, origin, mark or address the "
                f"reader cannot use (classes names failure "
                f"classes from {', '.join(FAILURE_CLASSES)}, "
                f"or none; origin is one of "
                f"{', '.join(CASE_ORIGINS)}; mark is one of "
                f"{', '.join(CASE_MARKS)}, or none; address "
                "is a comma-joined door or door.job list, or "
                "none) — the ledger is machine-written; "
                "repair or remove the line before its "
                "verdicts can be read"
            )
        rows.append(
            LedgerRow(
                **{key: record[key] for key in _ROW_KEYS},
                classes=classes,
                origin=origin,
                mark=mark,
                address=address,
            )
        )
    return rows, ""


def latest_by_case(rows: list[LedgerRow]) -> dict[str, LedgerRow]:
    """Each case's latest row: append order is time order,
    so the last row for a case is its standing verdict."""
    latest: dict[str, LedgerRow] = {}
    for row in rows:
        latest[row.case] = row
    return latest
