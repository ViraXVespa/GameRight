from __future__ import annotations
import hashlib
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


RUNS_FILE = "flow.jsonl"


SUMMARY_FILE = "FLOW-SUMMARY.md"


COMPLETIONS = ("complete", "partial", "failed")


QUALITY_VERDICTS = ("pass", "fail", "unproved")


USABILITIES = ("usable", "underscoped", "unusable")


G_SCENARIOS = ("disabled", "no-packet", "session-plan", "gameright-flow")


STEP_FIELDS = ("enabled", "impl", "language", "version")


def _die(msg: str) -> None:
    print(f"flowrecord: {msg}", file=sys.stderr)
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




def arm_hash(arm: str, pipeline: dict, g_scenario: str | None) -> str:
    """The arm descriptor's hash: the canonical JSON of the
    descriptor (arm name, per-step pipeline, G scenario),
    hashed — the campaign recorder's prompt_sha256 precedent,
    so two rows pool only when their descriptors are identical."""
    descriptor = {
        "arm": arm,
        "pipeline": pipeline,
        "g_scenario": g_scenario,
    }
    canonical = json.dumps(descriptor, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _check_pipeline(pipeline) -> dict:
    if not isinstance(pipeline, dict) or not pipeline:
        _die("the pipeline descriptor must be a non-empty object "
             "naming each step's enabled/impl/language/version")
    for step, entry in pipeline.items():
        if not isinstance(entry, dict):
            _die(f"pipeline step {step!r} must be an object")
        for field in STEP_FIELDS:
            if field not in entry:
                _die(f"pipeline step {step!r} names no {field!r} — "
                     "the descriptor records every step's shape")
        if not isinstance(entry["enabled"], bool):
            _die(f"pipeline step {step!r}: 'enabled' must be true or false")
    return pipeline


def validate_row(row: dict) -> None:
    """Refuse a row that breaks the corpus's measurement law.
    Shared by add (the row being recorded) and validate (every
    row standing in the file)."""
    if row.get("kind") != "flow-run":
        _die(f"a flow row's kind is 'flow-run', not {row.get('kind')!r}")
    for field in ("subject", "task", "arm", "gameright_version",
                  "provenance"):
        if not row.get(field):
            _die(f"a flow row must name its {field}")
    pipeline = _check_pipeline(row.get("pipeline"))
    if row.get("arm_hash") != arm_hash(row["arm"], pipeline,
                                       row.get("g_scenario")):
        _die("the row's arm_hash does not match its descriptor — "
             "rows pool by descriptor, and a mismatched hash would "
             "pool unlike arms")
    if row.get("g_scenario") is not None \
            and row["g_scenario"] not in G_SCENARIOS:
        _die(f"g_scenario must be one of {G_SCENARIOS} or null")
    if row.get("completion") not in COMPLETIONS:
        _die(f"completion must be one of {COMPLETIONS}")
    quality = row.get("quality")
    if not isinstance(quality, dict) \
            or quality.get("verdict") not in QUALITY_VERDICTS \
            or not quality.get("checks"):
        _die("quality must name a verdict (pass | fail | unproved) "
             "and the checks it rests on — correctness is the "
             "scorer's verdict against the subject's own checks, "
             "never the agent's say-so")
    if row.get("usability") not in USABILITIES:
        _die(f"usability must be one of {USABILITIES}")
    if row["usability"] != "usable" and not row.get("unusable_reason"):
        _die("an underscoped or unusable result names its reason — "
             "the design §6 log: arm, task, verdict, reason, so "
             "failures stay investigable")
    if row["completion"] == "complete":
        if quality["verdict"] != "pass":
            _die("a complete row must carry quality verdict 'pass' — "
                 "a run the subject's checks fail is a failed run, "
                 "not a completion")
        if row["usability"] != "usable":
            _die("a complete row must be usable — an efficiency "
                 "figure counts only on a usable result (design §5)")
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
        pipeline = json.loads(args.pipeline)
    except ValueError as exc:
        _die(f"--pipeline is not JSON: {exc}")
    row = {
        "kind": "flow-run",
        "subject": args.subject,
        "task": args.task,
        "arm": args.arm,
        "arm_hash": arm_hash(args.arm, pipeline, args.g_scenario),
        "pipeline": pipeline,
        "g_scenario": args.g_scenario,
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
        "reads_beyond_packet": args.reads_beyond_packet,
        "steps": args.steps,
        "duration_seconds": args.duration_seconds,
        "completion": args.completion,
        "quality": {"verdict": args.quality_verdict,
                    "checks": args.quality_checks},
        "usability": args.usability,
        "unusable_reason": args.unusable_reason or "",
        "gameright_version": args.gameright_version,
        "instrument": args.instrument,
        "date": args.date or date_cls.today().isoformat(),
        "provenance": args.provenance,
        "notes": args.notes or "",
    }
    validate_row(row)
    _append(results / RUNS_FILE, row)
    print(f"recorded flow-run: {row['subject']} {row['arm']} "
          f"{row['completion']}")
    return 0


def cmd_validate(args, results: Path) -> int:
    rows = _load(results / RUNS_FILE)
    for row in rows:
        validate_row(row)
    print(f"validated {len(rows)} flow row(s)")
    return 0
