#!/usr/bin/env python3
"""Record skills-programme benchmark rows and render their summary.

The skills programme (issue #543) is measured the way the rest of
this tree is measured: structured rows, appended through a
validating recorder, with the summary rendered from the rows and
never hand-edited — the results.jsonl / record.py discipline,
carried to a corpus of its own because the field contract differs.

Two append-only records live beside results.jsonl:

  results/skills.jsonl — one JSON object per run of an operation,
  two arms:
    {"kind": "skill-run", "skill" (name, or null on a without-skill
     row), "skill_version" (integer, or null), "operation",
     "arm" ("with-skill" | "without-skill"), "agent_id", "model",
     "input_tokens", "output_tokens", "total_tokens",
     "skill_tokens" (the skill text's own cost as loaded; 0 on a
     without-skill row), "tool_calls", "reads" (reads beyond the
     skill — the completion-without-extra-reads measure), "steps",
     "completion" ("complete" | "partial" | "failed"),
     "route" (the agent route the run exercised — "local" |
     "cloud" | "web", the store's closed vocabulary of issue
     #557; rows recorded before the route dimension carry no
     such key, and a row recorded without --route carries null:
     the dimension unrecorded, never a route invented),
     "gameright_version" (the harness version the run exercised;
     a tree build carries the tree marker, so programme evidence
     is never mistaken for a released-version measurement),
     "instrument" (the counter that produced the token numbers,
     named on the row), "date", "provenance", "notes"}

  results/skills-coverage.jsonl — the coverage series, also
  append-only: an operation's state changes by appending a newer
  row, and the current coverage is the latest row per operation:
    {"kind": "skill-coverage", "operation", "skill" (name or null),
     "state" ("none" | "unmeasured" | "measured"), "date",
     "provenance"}

Token numbers are facts the operator passes in; this script never
invents or fetches them. An unmeasured figure is recorded as null
rather than an invented number (the record.py doctrine for turns
and durations): a baseline row seeded from a report that carries
no token counts records nulls and cites the report as provenance.

Usage:
  skillrecord.py add --operation OP --arm with-skill|without-skill \
      --completion complete|partial|failed --gameright-version V \
      --provenance TEXT [--skill NAME] [--skill-version N] \
      [--route local|cloud|web] [--agent-id A] [--model M] \
      [--input-tokens N] \
      [--output-tokens N] [--total-tokens N] [--skill-tokens N] \
      [--tool-calls N] [--reads N] [--steps N] [--instrument NAME] \
      [--date D] [--notes T]
  skillrecord.py coverage --operation OP --state none|unmeasured|measured \
      [--skill NAME] --provenance TEXT [--date D]
  skillrecord.py render    regenerate results/SKILLS-SUMMARY.md
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date as date_cls
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "state" / "benchmarks" / "results"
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
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _append(path: Path, row: dict) -> None:
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")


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


def _median(values: list[int]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2


def render_summary(run_rows: list[dict], coverage_rows: list[dict]) -> str:
    lines = [
        "# Skills benchmark summary",
        "",
        "Rendered by `runner/skillrecord.py render` from "
        "`skills.jsonl` and `skills-coverage.jsonl`. Do not edit by hand.",
        "",
        "Rows from tree builds are programme evidence only; public "
        "claims wait for released-version measurements (the #110/#188 "
        "bar). Medians are over completed runs at n>=3; below that the "
        "runs are listed, not summarised.",
        "",
        "Scope: the operations are measured on the programme's "
        "fixture trees — the pack fixtures and the singles slices "
        "cut from them; these figures measure performance on trees "
        "like the fixtures, not on a real adopter's repo.",
        "",
        "## Coverage",
        "",
        "| Operation | Skill | State |",
        "|---|---|---|",
    ]
    latest: dict[str, dict] = {}
    for row in coverage_rows:
        latest[row["operation"]] = row
    for operation in sorted(latest):
        row = latest[operation]
        lines.append(f"| {operation} | {row['skill'] or '—'} | {row['state']} |")
    lines += [
        "",
        "Custody, stated once where the two sections meet: an "
        "operation stated unmeasured in Coverage has no "
        "fixture and ground truth in custody, whatever runs stand "
        "under its name in Runs below. Those runs are programme "
        "history — they measured what they measured when they "
        "ran — and no current grade stands against a custody "
        "ground truth for the operation. Coverage states "
        "custody, not history.",
        "",
        "## Runs",
        "",
    ]
    operations = sorted({row["operation"] for row in run_rows})
    if not operations:
        lines.append("No runs recorded yet.")
    for operation in operations:
        lines.append(f"### {operation}")
        lines.append("")
        for arm in ARMS:
            rows = [
                r for r in run_rows if r["operation"] == operation and r["arm"] == arm
            ]
            if not rows:
                lines.append(f"- {arm}: no runs recorded.")
                continue
            # Rows recorded since the route dimension (issue
            # #557) carry a route; older rows carry none and
            # group as the arm unqualified, so a summary over
            # pre-dimension rows renders exactly as it did.
            groups: list[tuple[str | None, list[dict]]] = []
            for row in rows:
                route = row.get("route")
                for key, members in groups:
                    if key == route:
                        members.append(row)
                        break
                else:
                    groups.append((route, [row]))
            for route, members in groups:
                label = arm if route is None else f"{arm} (route: {route})"
                done = [r for r in members if r["completion"] == "complete"]
                totals = [
                    r["total_tokens"]
                    for r in done
                    if r.get("total_tokens") is not None
                ]
                median = _median(totals)
                median_text = (
                    f"median total tokens {median:g} over {len(totals)} completed runs"
                    if median is not None and len(totals) >= 3
                    else f"{len(done)} of {len(members)} runs complete"
                )
                lines.append(
                    f"- {label}: {len(members)} run(s); {median_text}."
                )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def cmd_render(args, results: Path) -> int:
    text = render_summary(_load(results / RUNS_FILE), _load(results / COVERAGE_FILE))
    (results / SUMMARY_FILE).write_text(text, encoding="utf-8")
    print(f"rendered {SUMMARY_FILE}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="skillrecord", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Append one skill-run row.")
    add.add_argument("--operation", required=True)
    add.add_argument("--arm", required=True, choices=ARMS)
    add.add_argument("--completion", required=True, choices=COMPLETIONS)
    add.add_argument("--gameright-version", required=True)
    add.add_argument("--provenance", required=True)
    add.add_argument("--skill")
    add.add_argument("--skill-version", type=int)
    add.add_argument("--agent-id")
    add.add_argument("--model")
    add.add_argument("--input-tokens", type=int)
    add.add_argument("--output-tokens", type=int)
    add.add_argument("--total-tokens", type=int)
    add.add_argument("--skill-tokens", type=int)
    add.add_argument("--tool-calls", type=int)
    add.add_argument("--reads", type=int)
    add.add_argument("--steps", type=int)
    add.add_argument("--instrument")
    add.add_argument("--route", choices=ROUTES)
    add.add_argument("--date")
    add.add_argument("--notes")
    add.set_defaults(fn=cmd_add)

    coverage = sub.add_parser("coverage", help="Append one coverage row.")
    coverage.add_argument("--operation", required=True)
    coverage.add_argument("--state", required=True, choices=STATES)
    coverage.add_argument("--skill")
    coverage.add_argument("--provenance", required=True)
    coverage.add_argument("--date")
    coverage.set_defaults(fn=cmd_coverage)

    render = sub.add_parser("render", help="Regenerate SKILLS-SUMMARY.md.")
    render.set_defaults(fn=cmd_render)

    args = parser.parse_args(argv)
    return args.fn(args, RESULTS)


if __name__ == "__main__":
    raise SystemExit(main())
