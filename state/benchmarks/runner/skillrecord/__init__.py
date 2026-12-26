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
from .cli import main  # noqa: F401
from .render import (
    cmd_render,  # noqa: F401
    render_summary,  # noqa: F401
)
from .rows import (
    ARMS,  # noqa: F401
    COMPLETIONS,  # noqa: F401
    COVERAGE_FILE,  # noqa: F401
    RESULTS,  # noqa: F401
    ROUTES,  # noqa: F401
    RUNS_FILE,  # noqa: F401
    STATES,  # noqa: F401
    SUMMARY_FILE,  # noqa: F401
    cmd_add,  # noqa: F401
    cmd_coverage,  # noqa: F401
)
