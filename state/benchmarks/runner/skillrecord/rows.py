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


RUNS_FILE = "skills.jsonl"


COVERAGE_FILE = "skills-coverage.jsonl"


SUMMARY_FILE = "SKILLS-SUMMARY.md"


ARMS = ("with-skill", "without-skill")


COMPLETIONS = ("complete", "partial", "failed")


STATES = ("none", "unmeasured", "measured")


ROUTES = ("local", "cloud", "web")


def _die(msg: str) -> None:
    print(f"skillrecord: {msg}", file=sys.stderr)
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




def cmd_add(args, results: Path) -> int:
    if args.arm == "with-skill":
        if not args.skill or args.skill_version is None:
            _die("a with-skill row must name the skill and its version")
        # The skill's own token cost is a required field of the
        # schema; where no tokenizer for the harness's model is
        # available it records as null like any unmeasured
        # figure, with the reason carried in the row's notes —
        # never as an estimate wearing a measurement's clothes.
    else:
        if args.skill is not None or args.skill_version is not None:
            _die("a without-skill row names no skill and no skill version")
        if args.skill_tokens not in (None, 0):
            _die("a without-skill row's skill cost is 0 — there is no skill")
    total = args.total_tokens
    if total is None and args.input_tokens is not None and args.output_tokens is not None:
        total = args.input_tokens + args.output_tokens
    if total is not None and args.input_tokens is not None and args.output_tokens is not None:
        if total != args.input_tokens + args.output_tokens:
            _die("total tokens must equal input + output when all three are given")
    if (args.input_tokens is None) != (args.output_tokens is None):
        _die("input and output tokens are recorded together, or neither")
    if args.input_tokens is not None and not args.instrument:
        _die("token numbers require --instrument naming the counter")
    row = {
        "kind": "skill-run",
        "skill": args.skill,
        "skill_version": args.skill_version,
        "operation": args.operation,
        "arm": args.arm,
        "agent_id": args.agent_id,
        "model": args.model,
        "input_tokens": args.input_tokens,
        "output_tokens": args.output_tokens,
        "total_tokens": total,
        "skill_tokens": args.skill_tokens if args.skill_tokens is not None else 0,
        "tool_calls": args.tool_calls,
        "reads": args.reads,
        "steps": args.steps,
        "completion": args.completion,
        "route": args.route,
        "gameright_version": args.gameright_version,
        "instrument": args.instrument,
        "date": args.date or date_cls.today().isoformat(),
        "provenance": args.provenance,
        "notes": args.notes or "",
    }
    _append(results / RUNS_FILE, row)
    print(f"recorded skill-run: {row['operation']} {row['arm']} {row['completion']}")
    return 0


def cmd_coverage(args, results: Path) -> int:
    if args.state == "none" and args.skill is not None:
        _die("a coverage row in state 'none' names no skill")
    if args.state != "none" and not args.skill:
        _die(f"a coverage row in state {args.state!r} must name its skill")
    row = {
        "kind": "skill-coverage",
        "operation": args.operation,
        "skill": args.skill,
        "state": args.state,
        "date": args.date or date_cls.today().isoformat(),
        "provenance": args.provenance,
    }
    _append(results / COVERAGE_FILE, row)
    print(f"recorded coverage: {row['operation']} -> {row['state']}")
    return 0
