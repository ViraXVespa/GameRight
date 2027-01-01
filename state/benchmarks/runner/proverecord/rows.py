from __future__ import annotations
import json
import sys
from datetime import date as date_cls
from pathlib import Path


RESULTS = Path(__file__).resolve().parents[2] / "results"

import sys as _sys
_RUNNER_DIR = str(Path(__file__).resolve().parents[1])
if _RUNNER_DIR not in _sys.path:
    _sys.path.insert(0, _RUNNER_DIR)
import staterows  # noqa: E402


RUNS_FILE = "prove.jsonl"


SUMMARY_FILE = "PROVE-SUMMARY.md"


ARMS = ("with-skills", "without-skills")


SCENARIOS = ("shared", "solo")


COMPLETIONS = ("complete", "partial", "failed")


USABILITIES = ("usable", "underscoped", "unusable")


CLEAN_VERDICTS = ("pass", "fail")


COVERAGE_COUNTS = (
    "cases", "live", "skipped", "disabled",
    "uncovered_areas", "unrouted_cases", "unproved_cases",
    "unreached_shot_states",
)


FOUR_ZEROS = (
    "uncovered_areas", "unrouted_cases", "unproved_cases",
    "unreached_shot_states",
)


def _die(msg: str) -> None:
    print(f"proverecord: {msg}", file=sys.stderr)
    raise SystemExit(2)


def _load(path: Path) -> list[dict]:
    try:
        return staterows.load(path)
    except staterows.StateRowsError as exc:
        _die(str(exc))


def _append(path: Path, row: dict) -> None:
    try:
        staterows.append(path, row)
    except staterows.StateRowsError as exc:
        _die(str(exc))




def _check_coverage(coverage) -> dict:
    if not isinstance(coverage, dict):
        _die("coverage must be an object carrying the coverage "
             "read's counts")
    for field in COVERAGE_COUNTS:
        value = coverage.get(field)
        if not isinstance(value, int) or value < 0:
            _die(f"coverage.{field} must be a non-negative count, "
                 f"not {value!r} — the four zeros are recorded as "
                 "counts read by the scorer, never the agent's "
                 "say-so")
    if coverage["cases"] != (coverage["live"] + coverage["skipped"]
                             + coverage["disabled"]):
        _die("coverage.cases must equal live + skipped + disabled "
             "— the read's own arithmetic")
    return coverage


def _check_correctness(correctness) -> dict:
    if not isinstance(correctness, dict):
        _die("correctness must be an object carrying the clean "
             "verdict and the mutation counts")
    if correctness.get("clean_verdict") not in CLEAN_VERDICTS:
        _die(f"correctness.clean_verdict must be one of "
             f"{CLEAN_VERDICTS}")
    if not correctness.get("clean_checks"):
        _die("correctness.clean_checks names the checks the clean "
             "verdict rests on — correctness is the scorer's "
             "verdict against the subject's own behaviour, never "
             "the agent's say-so")
    planted = correctness.get("mutations_planted")
    caught = correctness.get("mutations_caught")
    missed = correctness.get("mutations_missed")
    if not isinstance(planted, int) or planted < 0 \
            or not isinstance(caught, int) or caught < 0 \
            or not isinstance(missed, list) \
            or not all(isinstance(m, str) for m in missed):
        _die("correctness mutation counts must be non-negative "
             "integers with the missed mutation ids listed")
    if caught + len(missed) != planted:
        _die("mutations_caught + len(mutations_missed) must equal "
             "mutations_planted — every planted defect is accounted "
             "for, caught or named missed")
    return correctness


def validate_row(row: dict) -> None:
    """Refuse a row that breaks the corpus's measurement law.
    Shared by add (the row being recorded) and validate (every
    row standing in the file)."""
    if row.get("kind") != "prove-setup-run":
        _die(f"a prove row's kind is 'prove-setup-run', not "
             f"{row.get('kind')!r}")
    for field in ("subject", "task", "gameright_version",
                  "provenance"):
        if not row.get(field):
            _die(f"a prove row must name its {field}")
    if row.get("arm") not in ARMS:
        _die(f"arm must be one of {ARMS}")
    if row.get("scenario") not in SCENARIOS:
        _die(f"scenario must be one of {SCENARIOS}")
    if not isinstance(row.get("rep"), int) or row["rep"] < 1:
        _die("rep must be a positive integer")
    coverage = _check_coverage(row.get("coverage"))
    correctness = _check_correctness(row.get("correctness"))
    if row.get("completion") not in COMPLETIONS:
        _die(f"completion must be one of {COMPLETIONS}")
    if row.get("usability") not in USABILITIES:
        _die(f"usability must be one of {USABILITIES}")
    if row["usability"] != "usable" and not row.get("unusable_reason"):
        _die("an underscoped or unusable result names its reason — "
             "the first-class failure log: arm, task, verdict, "
             "reason, so failures stay investigable")
    if row["completion"] == "complete":
        for field in FOUR_ZEROS:
            if coverage[field] != 0:
                _die(f"a complete row's coverage.{field} must be "
                     "zero — the design's four zeros are the "
                     "stand-up's definition of full")
        if correctness["clean_verdict"] != "pass":
            _die("a complete row must pass on the clean tree — a "
                 "suite red on the subject as it stands has not "
                 "stood it up")
        if correctness["mutations_caught"] \
                != correctness["mutations_planted"]:
            _die("a complete row must catch every planted mutation "
                 "— a suite that passes a seeded defect has proved "
                 "nothing (design §6, correctness both ways)")
        if row["usability"] != "usable":
            _die("a complete row must be usable — an efficiency "
                 "figure counts only on a usable result")
    tokens_in, tokens_out = row.get("input_tokens"), row.get("output_tokens")
    if (tokens_in is None) != (tokens_out is None):
        _die("input and output tokens are recorded together, or neither")
    if tokens_in is not None and not row.get("instrument"):
        _die("token numbers require --instrument naming the counter")
    total = row.get("total_tokens")
    if total is not None and tokens_in is not None \
            and total != tokens_in + tokens_out:
        _die("total tokens must equal input + output when all three "
             "are given")


def cmd_add(args, results: Path) -> int:
    try:
        coverage = json.loads(args.coverage)
        correctness = json.loads(args.correctness)
    except ValueError as exc:
        _die(f"--coverage/--correctness is not JSON: {exc}")
    row = {
        "kind": "prove-setup-run",
        "subject": args.subject,
        "task": args.task,
        "arm": args.arm,
        "scenario": args.scenario,
        "rep": args.rep,
        "agent_id": args.agent_id,
        "model": args.model,
        "input_tokens": args.input_tokens,
        "output_tokens": args.output_tokens,
        "total_tokens": args.total_tokens
        if args.total_tokens is not None
        else (
            args.input_tokens + args.output_tokens
            if args.input_tokens is not None
            and args.output_tokens is not None
            else None
        ),
        "tool_calls": args.tool_calls,
        "steps": args.steps,
        "duration_seconds": args.duration_seconds,
        "coverage": coverage,
        "correctness": correctness,
        "completion": args.completion,
        "usability": args.usability,
        "unusable_reason": args.unusable_reason or "",
        "gameright_version": args.gameright_version,
        "godot_version": args.godot_version,
        "instrument": args.instrument,
        "date": args.date or date_cls.today().isoformat(),
        "provenance": args.provenance,
        "notes": args.notes or "",
    }
    validate_row(row)
    _append(results / RUNS_FILE, row)
    print(f"recorded prove-setup-run: {row['subject']} {row['arm']} "
          f"{row['scenario']} rep {row['rep']} {row['completion']}")
    return 0


def cmd_validate(args, results: Path) -> int:
    rows = _load(results / RUNS_FILE)
    for row in rows:
        validate_row(row)
    print(f"validated {len(rows)} prove row(s)")
    return 0
