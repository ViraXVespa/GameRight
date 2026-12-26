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
from .cli import main  # noqa: F401
from .render import (
    cmd_render,  # noqa: F401
    render_summary,  # noqa: F401
)
from .rows import (
    ARMS,  # noqa: F401
    CLEAN_VERDICTS,  # noqa: F401
    COMPLETIONS,  # noqa: F401
    COVERAGE_COUNTS,  # noqa: F401
    FOUR_ZEROS,  # noqa: F401
    RESULTS,  # noqa: F401
    RUNS_FILE,  # noqa: F401
    SCENARIOS,  # noqa: F401
    SUMMARY_FILE,  # noqa: F401
    USABILITIES,  # noqa: F401
    cmd_add,  # noqa: F401
    cmd_validate,  # noqa: F401
    validate_row,  # noqa: F401
)
from .rows import _load  # noqa: F401
