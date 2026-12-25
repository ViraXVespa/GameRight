from __future__ import annotations
import fnmatch
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from gameright.core.found import _rel, _walk
from ..cases import CASE_ORIGINS, PROVE_CASES_FILE, Case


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
