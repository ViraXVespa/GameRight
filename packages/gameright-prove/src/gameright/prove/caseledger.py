"""prove case ledger — verdicts, fingerprints, staleness
(issue #545, slice S2).

The runner (``caserunner``) appends one row per case outcome
to the tree's verdict ledger, ``design/prove-ledger.jsonl`` —
append-only JSON lines, machine-written. Each row names the
case, its verdict, the case's fingerprint at the run, the
judge kind, the judging install (the #515/#516 gate's stamp:
a verdict that cannot name the install that produced it is
not a verdict), the instant, and one line of detail. Since
slice S4 a row also names the case's origin (declared or
derived) and, on a FAIL row, the failure classes the
verdict carried — the classes the case declares, recorded
with the verdict, so the standing record classifies the
failure and not just the run's output. Rows written before
S4 carry neither key; the reader defaults them (declared,
no classes) rather than refusing a standing record. Since
the run discipline landed (issue #747) a row also carries
its mark, where the discipline made one: flaky (the case
failed, then passed on the identical rerun — the row's
verdict is the rerun's PASS) or red-on-main (the case
failed here and at the change set's base — the row's
verdict stands FAIL, carried rather than taxed to the
change). Rows written before the discipline carry no
mark key; the reader defaults it to none, the same rule.

A case's fingerprint (design §5, DD #717's rule) covers three
things: its declaration (the case's own settings — identity,
covers, route, run, judge kind and the judge's parameters;
the ``why`` prose is not in it, because rewording a claim
does not stale its proof), the bytes of its inputs (the
files its ``when`` patterns match in the tree — or every
file, for a case with no path patterns, which stands guard
over the whole tree), and nothing else. A shot case's
inputs always include its flow's definition file, whatever
its route matches: the flow's bytes determine the states
the flow stands for, so a flow edit stales its verdict.
The declaration file and the ledger itself are never
inputs — a ledger that staled its own verdicts by growing
would make every verdict stale the moment it was written.

Staleness is a comparison, not a judgement: the coverage
read recomputes each live case's fingerprint and compares
it with the fingerprint on the case's latest ledger row.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from gameright.core.found import _rel, _walk

from .cases import CASE_ORIGINS, PROVE_CASES_FILE, Case
from .ruleset import FAILURE_CLASSES
from gameright.core.doclayout import tree_path


PROVE_LEDGER_FILE = "design/prove-ledger.jsonl"

# The verdicts a ledger row can carry. PASS and FAIL are
# judged verdicts; UNRUNNABLE is the run that could not
# start (or a check that declined to judge); SKIPPED is the
# record of a case that stood skipped or disabled — written
# so the record shows it, never counted as a run.
CASE_VERDICTS = ("PASS", "FAIL", "UNRUNNABLE", "SKIPPED")

# The marks the run discipline can put on a row (issue
# #747): flaky — the verdict is a rerun's pass over a
# first failure; red-on-main — the failure stands at the
# change set's base too, so the run carries it rather
# than taxing the change with it. An unmarked row (the
# standing default, and every row written before the
# discipline) carries the empty string.
CASE_MARKS = ("flaky", "red-on-main")

_ROW_KEYS = (
    "case",
    "verdict",
    "fingerprint",
    "judge",
    "judged_by",
    "judge_version",
    "judge_via",
    "at",
    "detail",
)


@dataclass(frozen=True)
class LedgerRow:
    """One recorded case verdict, as written to the ledger.
    ``classes`` is the failure classes the verdict carried,
    comma-joined as the run's face renders them — set on a
    FAIL row whose case declares classes, empty otherwise.
    ``origin`` is the case's provenance (declared/derived).
    Both default to their pre-S4 readings for rows written
    before the keys existed. ``mark`` is the run
    discipline's mark (issue #747: flaky or red-on-main),
    defaulting the same way for rows written before it.
    ``address`` is the door.job address(es) the verdict
    carried, comma-joined as the run's face renders them
    (issue #1227) — the tree's row→door join over the areas
    the case covers, at the cases job where a joined door
    carries one — defaulting the same way for rows written
    before the key existed, and empty where the join
    governs no area the case covers."""

    case: str
    verdict: str
    fingerprint: str
    judge: str
    judged_by: str
    judge_version: str
    judge_via: str
    at: str
    detail: str
    classes: str = ""
    origin: str = "declared"
    mark: str = ""
    address: str = ""


def now_stamp() -> str:
    """The current instant, UTC, in the ledger's format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tree_files(root: Path) -> list[str]:
    """The tree's files, relative and sorted — the walk the
    whole cases family shares (the coverage read's walk, the
    fingerprint's input universe)."""
    files: list[str] = []
    for dirpath, filenames in _walk(root):
        for name in filenames:
            files.append(_rel(root, dirpath / name))
    return sorted(files)


# The shot protocol's flow dir (godot-shot's
# protocol.FLOW_DIR), named here because gameright-prove
# carries no godot-shot dependency.
SHOT_FLOW_DIR = "tools/data/shot-flows"


def _flow_input(root: Path, case: Case) -> str | None:
    """A shot case's flow definition, as a tree-relative
    input path — or None when no file answers to the case's
    flow name (the run then answers UNRUNNABLE)."""
    name = case.flow
    candidate = root / name
    if candidate.is_file():
        return name.replace("\\", "/")
    leaf = name if name.endswith(".json") else f"{name}.json"
    flow_path = root / SHOT_FLOW_DIR / leaf
    if flow_path.is_file():
        return f"{SHOT_FLOW_DIR}/{leaf}"
    return None


def case_inputs(root: Path, case: Case, files: list[str] | None = None) -> list[str]:
    """The files a case's fingerprint covers: the tree files
    its ``when`` patterns match — or every tree file, for a
    case declaring no path patterns (a status-triggered or
    routeless case stands guard over the whole tree) — plus,
    for a shot case, its flow's definition file, whatever
    the route matches. The declaration and ledger are never
    inputs."""
    universe = tree_files(root) if files is None else files
    candidates = [
        path
        for path in universe
        if path not in (PROVE_CASES_FILE, PROVE_LEDGER_FILE)
    ]
    if not case.when:
        inputs = candidates
    else:
        inputs = [
            path
            for path in candidates
            if any(fnmatch.fnmatchcase(path, pattern) for pattern in case.when)
        ]
    if case.judge == "shot":
        flow_rel = _flow_input(root, case)
        if flow_rel is not None and flow_rel not in inputs:
            inputs = sorted(inputs + [flow_rel])
    return inputs


def _declaration_form(case: Case) -> dict:
    """The case's settings as fingerprint data: everything
    that decides what runs and how it is judged. ``why`` is
    prose and stays out (see the module docstring)."""
    return {
        "id": case.id,
        "covers": list(case.covers),
        "when": list(case.when),
        "when_status": list(case.when_status),
        "run": case.run,
        "run_kind": case.run_kind,
        "judge": case.judge,
        "expect_present": list(case.expect_present),
        "expect_absent": list(case.expect_absent),
        "flow": case.flow,
        "classes": list(case.classes),
        "exclusive": case.exclusive,
        "enabled": case.enabled,
        "skip": case.skip,
    }


def case_fingerprint(
    root: Path, case: Case, files: list[str] | None = None
) -> tuple[str, str]:
    """(fingerprint, problem): the case's fingerprint over
    its declaration and its inputs' bytes. problem is set
    when an input cannot be read — the fingerprint then
    names nothing, and the caller decides what an
    unfingerprintable case is (the runner: unrunnable; the
    coverage read: unproved, with this problem as its
    reason)."""
    digest = hashlib.sha256()
    digest.update(
        json.dumps(_declaration_form(case), sort_keys=True).encode("utf-8")
    )
    for rel in case_inputs(root, case, files):
        try:
            data = (root / rel).read_bytes()
        except OSError as exc:
            return "", (
                f"its input {rel} cannot be read "
                f"({exc.strerror or exc})"
            )
        digest.update(rel.encode("utf-8"))
        digest.update(hashlib.sha256(data).digest())
    return digest.hexdigest(), ""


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
