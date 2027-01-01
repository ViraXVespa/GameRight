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


ROWS_FILE = "packs.jsonl"


SUMMARY_FILE = "PACKS-SUMMARY.md"


ARMS = ("with-pack", "without-pack", "singles")


DRAIN_ARMS = ("resident", "absent")


COMPLETIONS = ("complete", "partial", "failed")


ROUTES = ("local", "cloud", "web")


INTERACTION_CLASSES = (
    "contradictory-remedies",
    "vocabulary-collision",
    "output-input-mismatch",
    "duplicated-work",
    "ordering-interference",
    "remedy-loops",
    "context-cost",
    "configuration-interference",
)


BLEED_CLASSES = ("remedy", "term", "step")


UNMODIFIED = "unmodified"


def _die(msg: str) -> None:
    print(f"packrecord: {msg}", file=sys.stderr)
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




def _json_arg(text: str | None, what: str):
    if text is None:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        _die(f"--{what} is not valid JSON: {exc}")


def _modifications(args) -> dict:
    mods = _json_arg(args.modifications, "modifications") or {}
    if not isinstance(mods, dict) or not all(
        isinstance(v, list) for v in mods.values()
    ):
        _die("--modifications must be a JSON object of "
             "{skill: [modification words]}")
    if args.configuration == UNMODIFIED and mods:
        _die("an 'unmodified' configuration carries no modifications")
    if args.configuration != UNMODIFIED and not mods:
        _die("a modifying configuration must record the per-skill "
             "modifications the product's load produced — the row "
             "states its configuration from the load record, "
             "not from a fixture's say-so")
    return mods


def _tokens(args) -> tuple[int | None, int | None, int | None]:
    total = args.total_tokens
    if total is None and args.input_tokens is not None \
            and args.output_tokens is not None:
        total = args.input_tokens + args.output_tokens
    if total is not None and args.input_tokens is not None \
            and args.output_tokens is not None:
        if total != args.input_tokens + args.output_tokens:
            _die("total tokens must equal input + output when all "
                 "three are given")
    if (args.input_tokens is None) != (args.output_tokens is None):
        _die("input and output tokens are recorded together, "
             "or neither")
    if args.input_tokens is not None and not args.instrument:
        _die("token numbers require --instrument naming the counter")
    return args.input_tokens, args.output_tokens, total


def _graded(args) -> tuple[int | None, int | None]:
    if (args.graded_scored is None) != (args.graded_of is None):
        _die("--graded-scored and --graded-of are recorded together")
    if args.graded_scored is not None and args.graded_of is not None:
        if args.graded_of <= 0 or not 0 <= args.graded_scored <= args.graded_of:
            _die("the graded score must stand within its ground truth")
    return args.graded_scored, args.graded_of


def _interactions(args) -> list[dict]:
    items = _json_arg(args.interactions, "interactions") or []
    if not isinstance(items, list):
        _die("--interactions must be a JSON list")
    for item in items:
        if not isinstance(item, dict) or item.get("class") \
                not in INTERACTION_CLASSES:
            _die("each interaction names one of the eight classes: "
                 + ", ".join(INTERACTION_CLASSES))
        if not isinstance(item.get("planted"), bool) \
                or not item.get("note"):
            _die("each interaction carries 'planted' (true/false) "
                 "and a 'note' naming what was observed")
    return items


def cmd_add(args, results: Path) -> int:
    if args.arm == "singles" and not args.member:
        _die("a singles-arm row names the member operation it measures")
    if args.arm != "singles" and args.member:
        _die("only a singles-arm row names a member operation")
    mods = _modifications(args)
    input_tokens, output_tokens, total = _tokens(args)
    scored, of = _graded(args)
    row = {
        "kind": "pack-run",
        "pack": args.pack,
        "pack_version": args.pack_version,
        "fixture": args.fixture,
        "arm": args.arm,
        "member": args.member,
        "configuration": args.configuration,
        "modifications": mods,
        "agent_id": args.agent_id,
        "model": args.model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total,
        "tool_calls": args.tool_calls,
        "reads": args.reads,
        "steps": args.steps,
        "completion": args.completion,
        "graded_scored": scored,
        "graded_of": of,
        "steering": args.steering,
        "stops": args.stops,
        "downstream": args.downstream,
        "interactions": _interactions(args),
        "route": args.route,
        "gameright_version": args.gameright_version,
        "instrument": args.instrument,
        "date": args.date or date_cls.today().isoformat(),
        "provenance": args.provenance,
        "notes": args.notes or "",
    }
    _append(results / ROWS_FILE, row)
    print(f"recorded pack-run: {row['pack']} {row['arm']} "
          f"{row['completion']}")
    return 0
