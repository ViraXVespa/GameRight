#!/usr/bin/env python3
"""Record flow-programme benchmark rows and render their summary.

The GUIP mechanics programme (issue #552) is measured the way the
rest of this tree is measured: structured rows, appended through
a validating recorder, with the summary rendered from the rows
and never hand-edited — the results.jsonl / record.py discipline,
carried to a corpus of its own because the field contract differs
(the skillrecord.py shape, per the design's §9).

One append-only record lives beside results.jsonl:

  results/flow.jsonl — one JSON object per run of a flow cell:
    {"kind": "flow-run", "subject", "task" (the subject's task
     id), "arm" (the arm's name), "arm_hash" (sha256 of the
     canonical arm descriptor), "pipeline" (per-step descriptor:
     {step: {"enabled", "impl", "language", "version"}}),
     "g_scenario" ("disabled" | "no-packet" | "session-plan" |
     "gameright-flow" | null — the design §4 dimension; null where
     the arm is not a G-scenario cell), "agent_id", "model",
     "input_tokens", "output_tokens", "total_tokens",
     "tool_calls", "reads_beyond_packet", "steps",
     "duration_seconds", "completion" ("complete" | "partial" |
     "failed"), "quality" ({"verdict": "pass" | "fail" |
     "unproved", "checks": text — the scorer's verdict against
     the subject's own checks, never the agent's say-so}),
     "usability" ("usable" | "underscoped" | "unusable"),
     "unusable_reason" (required unless usability is "usable" —
     the design §6 first-class failure log: arm, task, verdict,
     reason), "gameright_version", "instrument" (the counter
     that produced the token numbers, named on the row),
     "date", "provenance", "notes"}

The measurement law the recorder enforces (design §5, #188):

- An efficiency figure counts only on a usable result: a row
  whose completion is "complete" must carry quality verdict
  "pass" and usability "usable". A cheaper run that produced an
  unusable result is a failed or partial run, never a win.
- Tokens are recorded split in/out with the instrument named;
  an unmeasured figure records as null with the reason carried
  in the row's notes — never an invented number. Input and
  output are recorded together or neither, and a total, when
  present beside both, must equal their sum.
- Medians in the rendered summary are over successful runs
  only, and quoted only at n>=3 successful runs; failed runs
  count in the cell's success rate.

Usage:
  flowrecord.py add --subject S --task T --arm A --pipeline JSON \
      --completion complete|partial|failed --quality-verdict \
      pass|fail|unproved --quality-checks TEXT \
      --usability usable|underscoped|unusable \
      --gameright-version V --provenance TEXT \
      [--g-scenario disabled|no-packet|session-plan|gameright-flow] \
      [--unusable-reason TEXT] [--agent-id A] [--model M] \
      [--input-tokens N] [--output-tokens N] [--total-tokens N] \
      [--tool-calls N] [--reads-beyond-packet N] [--steps N] \
      [--duration-seconds F] [--instrument NAME] [--date D] \
      [--notes T]
  flowrecord.py validate   re-validate every row in flow.jsonl
  flowrecord.py render     regenerate results/FLOW-SUMMARY.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date as date_cls
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "state" / "benchmarks" / "results"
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
        "# Flow benchmark summary",
        "",
        "Rendered by `runner/flowrecord.py render` from "
        "`flow.jsonl`. Do not edit by hand.",
        "",
        "Rows from tree builds are programme evidence only; public "
        "claims wait for released-version measurements (the "
        "#110/#188 bar). Medians are over successful runs only, "
        "quoted at n>=3 successful runs; failed runs count in the "
        "cell's success rate. An efficiency figure counts only on "
        "a usable result (design §5).",
        "",
        "Scope: the flow subjects are tiny planted trees "
        "(2–3.5 KB); these figures measure those shapes.",
        "",
        "## Cells",
        "",
        "| Subject | Arm | G scenario | Runs | Complete | Success rate | Median total tokens (successful) |",
        "|---|---|---|---|---|---|---|",
    ]
    cells: dict[tuple, list[dict]] = {}
    for row in rows:
        key = (row["subject"], row["arm"], row.get("g_scenario"))
        cells.setdefault(key, []).append(row)
    for (subject, arm, scenario), members in sorted(
            cells.items(), key=lambda item: (item[0][0], item[0][1])):
        done = [r for r in members if r["completion"] == "complete"]
        totals = [r["total_tokens"] for r in done
                  if r.get("total_tokens") is not None]
        median = _median(totals)
        median_text = (
            f"{median:g} over {len(totals)}"
            if median is not None and len(totals) >= 3
            else "—"
        )
        rate = f"{len(done)}/{len(members)}"
        lines.append(
            f"| {subject} | {arm} | {scenario or '—'} | "
            f"{len(members)} | {len(done)} | {rate} | {median_text} |"
        )
    lines += ["", "## Per-cell detail", ""]
    for (subject, arm, scenario), members in sorted(
            cells.items(), key=lambda item: (item[0][0], item[0][1])):
        lines.append(f"### {subject} — {arm}"
                     + (f" (G: {scenario})" if scenario else ""))
        lines.append("")
        for row in members:
            tokens = (
                f"tokens in {row['input_tokens']} / out "
                f"{row['output_tokens']}"
                if row.get("input_tokens") is not None
                else "tokens unmeasured (see notes)"
            )
            lines.append(
                f"- {row['completion']} — quality "
                f"{row['quality']['verdict']}, usability "
                f"{row['usability']}; {tokens}; steps "
                f"{row.get('steps')}; tool calls "
                f"{row.get('tool_calls')}; reads beyond packet "
                f"{row.get('reads_beyond_packet')}."
            )
        lines.append("")
    lines += ["## Unusable results (design §6)", ""]
    unusable = [r for r in rows if r["usability"] != "usable"]
    if not unusable:
        lines.append("None recorded.")
    for row in unusable:
        lines.append(
            f"- {row['subject']} / {row['task']} — arm {row['arm']}: "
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
    parser = argparse.ArgumentParser(prog="flowrecord", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Append one flow-run row.")
    add.add_argument("--subject", required=True)
    add.add_argument("--task", required=True)
    add.add_argument("--arm", required=True)
    add.add_argument("--pipeline", required=True,
                     help="JSON descriptor: per-step enabled/impl/"
                          "language/version")
    add.add_argument("--g-scenario", choices=G_SCENARIOS)
    add.add_argument("--completion", required=True, choices=COMPLETIONS)
    add.add_argument("--quality-verdict", required=True,
                     choices=QUALITY_VERDICTS)
    add.add_argument("--quality-checks", required=True)
    add.add_argument("--usability", required=True, choices=USABILITIES)
    add.add_argument("--unusable-reason")
    add.add_argument("--gameright-version", required=True)
    add.add_argument("--provenance", required=True)
    add.add_argument("--agent-id")
    add.add_argument("--model")
    add.add_argument("--input-tokens", type=int)
    add.add_argument("--output-tokens", type=int)
    add.add_argument("--total-tokens", type=int)
    add.add_argument("--tool-calls", type=int)
    add.add_argument("--reads-beyond-packet", type=int)
    add.add_argument("--steps", type=int)
    add.add_argument("--duration-seconds", type=float)
    add.add_argument("--instrument")
    add.add_argument("--date")
    add.add_argument("--notes")
    add.set_defaults(fn=cmd_add)

    validate = sub.add_parser("validate", help="Re-validate every row.")
    validate.set_defaults(fn=cmd_validate)

    render = sub.add_parser("render", help="Regenerate FLOW-SUMMARY.md.")
    render.set_defaults(fn=cmd_render)

    args = parser.parse_args(argv)
    return args.fn(args, RESULTS)


if __name__ == "__main__":
    raise SystemExit(main())
