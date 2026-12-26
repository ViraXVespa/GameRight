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
from .cli import main  # noqa: F401
from .render import (
    cmd_render,  # noqa: F401
    render_summary,  # noqa: F401
)
from .rows import (
    COMPLETIONS,  # noqa: F401
    G_SCENARIOS,  # noqa: F401
    QUALITY_VERDICTS,  # noqa: F401
    RESULTS,  # noqa: F401
    RUNS_FILE,  # noqa: F401
    STEP_FIELDS,  # noqa: F401
    SUMMARY_FILE,  # noqa: F401
    USABILITIES,  # noqa: F401
    arm_hash,  # noqa: F401
    cmd_add,  # noqa: F401
    cmd_validate,  # noqa: F401
    validate_row,  # noqa: F401
)
from .rows import _load  # noqa: F401
