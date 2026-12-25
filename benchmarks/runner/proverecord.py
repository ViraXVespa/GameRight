#!/usr/bin/env python3
"""Record Full-setup benchmark rows and render their summary.

The Prove programme (issue #545) is measured the way the rest of
this tree is measured: structured rows, appended through a
validating recorder, with the summary rendered from the rows and
never hand-edited — the flowrecord.py discipline, carried to a
corpus of its own because the field contract differs (the design
§6 measures: coverage completeness, correctness both ways, cost).

One append-only record lives beside results.jsonl:

  results/prove.jsonl — one JSON object per run of a setup cell:
    {"kind": "prove-setup-run", "subject", "task" (the subject's
     job id), "arm" ("with-skills" | "without-skills" — the
     programme's bundled setup skills consumed, or withheld),
     "scenario" ("shared" | "solo" — the setup profile the tree
     was stood up under, the cross-programme scenario dimension),
     "rep", "agent_id", "model", "input_tokens",
     "output_tokens", "total_tokens", "tool_calls", "steps"
     (the agent's message count where the runtime attributes
     usage per message; null on runs it records as one message —
     tool_calls carries the action count there),
     "duration_seconds",
     "coverage" (the scorer's read of the shipped `prove
     coverage` on the finished tree: {"cases", "live", "skipped",
     "disabled", "uncovered_areas", "unrouted_cases",
     "unproved_cases", "unreached_shot_states"} — the design's
     four zeros as counts),
     "correctness" ({"clean_verdict": "pass" | "fail",
     "clean_checks": text, "mutations_planted",
     "mutations_caught", "mutations_missed": [ids]} — the
     stood-up suite re-run on the clean tree, then against the
     scorer-custody mutation set: a suite that passes the
     planted defects has proved nothing),
     "completion" ("complete" | "partial" | "failed"),
     "usability" ("usable" | "underscoped" | "unusable"),
     "unusable_reason" (required unless usability is "usable" —
     the first-class failure log: arm, task, verdict, reason),
     "gameright_version", "godot_version" (the host's Godot,
     recorded never staged; null on rows that never touch it),
     "instrument" (the counter that produced the token numbers,
     named on the row), "date", "provenance", "notes"}

The measurement law the recorder enforces (design §6, #188):

- A "complete" row must carry the four zeros at zero, a clean
  pass, every planted mutation caught, and usability "usable".
  A full-coverage read over a suite that cannot catch a planted
  defect is not a completion — correctness runs both ways.
- Tokens are recorded split in/out with the instrument named;
  an unmeasured figure records as null with the reason carried
  in the row's notes — never an invented number. Input and
  output are recorded together or neither, and a total, when
  present beside both, must equal their sum.
- Medians in the rendered summary are over successful runs
  only, and quoted only at n>=3 successful runs; failed runs
  count in the cell's success rate.

Usage:
  proverecord.py add --subject S --task T \
      --arm with-skills|without-skills --scenario shared|solo \
      --rep N --coverage JSON --correctness JSON \
      --completion complete|partial|failed \
      --usability usable|underscoped|unusable \
      --gameright-version V --provenance TEXT \
      [--unusable-reason TEXT] [--agent-id A] [--model M] \
      [--input-tokens N] [--output-tokens N] [--total-tokens N] \
      [--tool-calls N] [--steps N] [--duration-seconds F] \
      [--instrument NAME] [--godot-version V] [--date D] \
      [--notes T]
  proverecord.py validate   re-validate every row in prove.jsonl
  proverecord.py render     regenerate results/PROVE-SUMMARY.md
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date as date_cls
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "state" / "benchmarks" / "results"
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


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2


def render_summary(rows: list[dict]) -> str:
    lines = [
        "# Prove Full-setup benchmark summary",
        "",
        "Rendered by `runner/proverecord.py render` from "
        "`prove.jsonl`. Do not edit by hand.",
        "",
        "Rows from tree builds are programme evidence only; public "
        "claims wait for released-version measurements (the "
        "#110/#188 bar). Medians are over successful runs only, "
        "quoted at n>=3 successful runs; failed runs count in the "
        "cell's success rate. An efficiency figure counts only on "
        "a usable result. Correctness runs both ways: a stood-up "
        "suite must pass the subject clean and catch the planted "
        "defects (the mutation set stays in scorer custody).",
        "",
        "Scope: the prove subjects are small planted projects "
        "(8–12 KB); these figures measure those shapes.",
        "",
        "## Cells",
        "",
        "| Subject | Arm | Scenario | Runs | Complete | Success rate | Median total tokens (successful) | Mutations caught (all runs) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    cells: dict[tuple, list[dict]] = {}
    for row in rows:
        key = (row["subject"], row["arm"], row["scenario"])
        cells.setdefault(key, []).append(row)
    for (subject, arm, scenario), members in sorted(cells.items()):
        done = [r for r in members if r["completion"] == "complete"]
        totals = [r["total_tokens"] for r in done
                  if r.get("total_tokens") is not None]
        median = _median(totals)
        median_text = (
            f"{median:g} over {len(totals)}"
            if median is not None and len(totals) >= 3
            else "—"
        )
        caught = sum(r["correctness"]["mutations_caught"]
                     for r in members)
        planted = sum(r["correctness"]["mutations_planted"]
                      for r in members)
        lines.append(
            f"| {subject} | {arm} | {scenario} | {len(members)} | "
            f"{len(done)} | {len(done)}/{len(members)} | "
            f"{median_text} | {caught}/{planted} |"
        )
    lines += ["", "## Per-cell detail", ""]
    for (subject, arm, scenario), members in sorted(cells.items()):
        lines.append(f"### {subject} — {arm} ({scenario})")
        lines.append("")
        for row in sorted(members, key=lambda r: r["rep"]):
            cov = row["coverage"]
            cor = row["correctness"]
            tokens = (
                f"tokens in {row['input_tokens']} / out "
                f"{row['output_tokens']}"
                if row.get("input_tokens") is not None
                else "tokens unmeasured (see notes)"
            )
            missed = ", ".join(cor["mutations_missed"]) or "none"
            steps = (f"steps {row['steps']}; "
                     if row.get("steps") is not None else "")
            lines.append(
                f"- rep {row['rep']}: {row['completion']} — "
                f"usability {row['usability']}; coverage zeros "
                f"(uncovered {cov['uncovered_areas']}, unrouted "
                f"{cov['unrouted_cases']}, unproved "
                f"{cov['unproved_cases']}, unreached "
                f"{cov['unreached_shot_states']}) over "
                f"{cov['cases']} cases; clean "
                f"{cor['clean_verdict']}; mutations "
                f"{cor['mutations_caught']}/"
                f"{cor['mutations_planted']} caught (missed: "
                f"{missed}); {tokens}; {steps}"
                f"tool calls {row.get('tool_calls')}."
            )
        lines.append("")
    lines += ["## Unusable results", ""]
    unusable = [r for r in rows if r["usability"] != "usable"]
    if not unusable:
        lines.append("None recorded.")
    for row in unusable:
        lines.append(
            f"- {row['subject']} / {row['task']} — arm "
            f"{row['arm']} ({row['scenario']} rep {row['rep']}): "
            f"{row['usability']}: {row['unusable_reason']}"
        )
    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def cmd_render(args, results: Path) -> int:
    text = render_summary(_load(results / RUNS_FILE))
    (results / SUMMARY_FILE).write_text(text, encoding="utf-8")
    print(f"rendered {SUMMARY_FILE}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="proverecord",
                                     description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Append one prove-setup-run row.")
    add.add_argument("--subject", required=True)
    add.add_argument("--task", required=True)
    add.add_argument("--arm", required=True, choices=ARMS)
    add.add_argument("--scenario", required=True, choices=SCENARIOS)
    add.add_argument("--rep", required=True, type=int)
    add.add_argument("--coverage", required=True,
                     help="JSON: the coverage read's counts")
    add.add_argument("--correctness", required=True,
                     help="JSON: clean verdict + mutation counts")
    add.add_argument("--completion", required=True,
                     choices=COMPLETIONS)
    add.add_argument("--usability", required=True,
                     choices=USABILITIES)
    add.add_argument("--unusable-reason")
    add.add_argument("--gameright-version", required=True)
    add.add_argument("--provenance", required=True)
    add.add_argument("--agent-id")
    add.add_argument("--model")
    add.add_argument("--input-tokens", type=int)
    add.add_argument("--output-tokens", type=int)
    add.add_argument("--total-tokens", type=int)
    add.add_argument("--tool-calls", type=int)
    add.add_argument("--steps", type=int)
    add.add_argument("--duration-seconds", type=float)
    add.add_argument("--instrument")
    add.add_argument("--godot-version")
    add.add_argument("--date")
    add.add_argument("--notes")
    add.set_defaults(fn=cmd_add)

    validate = sub.add_parser("validate",
                              help="Re-validate every row.")
    validate.set_defaults(fn=cmd_validate)

    render = sub.add_parser("render",
                            help="Regenerate PROVE-SUMMARY.md.")
    render.set_defaults(fn=cmd_render)

    args = parser.parse_args(argv)
    return args.fn(args, RESULTS)


if __name__ == "__main__":
    raise SystemExit(main())
