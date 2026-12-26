#!/usr/bin/env python3
"""Record skill-pack benchmark rows and render their summary.

The pack programme (issue #663) measures skills in conjunction:
one composite job run with a whole pack loaded, with none, and as
the sum of its singles — each operation's fixture sliced from the
same composite tree, so the comparison sum is measured on the
same ground truth, never assumed. This recorder is the pack
programme's counterpart to skillrecord.py: structured rows,
appended through a validating recorder, the summary rendered from
the rows and never hand-edited.

One append-only record lives beside the skills corpus:

  results/packs.jsonl — two row kinds:

    {"kind": "pack-run", "pack", "pack_version", "fixture",
     "arm" ("with-pack" | "without-pack" | "singles"),
     "member" (the operation a singles-arm row measures; null on
     the other arms), "configuration" (the configuration's name —
     "unmodified" when the pack carries none for this run),
     "modifications" (the load record's per-skill modification
     words, from the product's own load: {skill: [words]}; empty
     exactly when the configuration is "unmodified"),
     "agent_id", "model", "input_tokens", "output_tokens",
     "total_tokens", "tool_calls", "reads", "steps",
     "completion" ("complete" | "partial" | "failed"),
     "graded_scored", "graded_of" (the widened schema's graded
     ground truth), "steering", "stops" (the widened schema's
     counts), "downstream" (the downstream gates' re-run verdict
     over the run's product, or null),
     "interactions" ([{"class", "planted", "note"}] — every
     interaction failure observed, in the eight classes, whether
     or not it changed the outcome; a planted class no run
     triggers is recorded as untriggered on the batch's closing
     row, never as absent),
     "route", "gameright_version", "instrument", "date",
     "provenance", "notes"}

    {"kind": "pack-drain", "subject" (a pack's or a single
     skill's name), "subject_kind" ("pack" | "skill"),
     "pack_version" (packs only), "configuration",
     "modifications", "arm" ("resident" | "absent"),
     "probe" (always "probe-set-v1" — the fixed set below),
     "agent_id", "model", "input_tokens", "output_tokens",
     "total_tokens", "steps", "graded_scored", "graded_of",
     "bleed" ([{"class" ("remedy" | "term" | "step"), "note"}]),
     "route", "gameright_version", "instrument", "date",
     "provenance", "notes"}

Stated-form discipline (the design's, enforced here where a
recorder can enforce it):

  - Every row names its configuration state. A row under a
    modifying configuration carries the configuration's name and
    the per-skill modifications the product's load record
    produced — never a fixture's paraphrase; the recorder
    refuses a modifying configuration with no modifications
    recorded, and an "unmodified" row carrying any.
  - A singles-arm row names the member operation it measures;
    the other arms name none.
  - Token numbers are facts the operator passes in; this script
    never invents or fetches them, and an unmeasured figure
    records as null (the record.py doctrine).

The conjunction read is `compare`: per dimension —
total tokens, input tokens, steps, graded quality, stops — the
with-pack figures against the control's and against the sum of
the singles' figures on the same fixture and configuration,
medians over completed runs at n>=3 per the corpus rule (below
that, the runs are listed and no relation is stated). Worse
than the sum is interference, better is synergy, equal (within
the stated tolerance, 1% of the sum) is additivity — stated per
dimension, never as one blended score. A member with no
completed singles rows makes the sum incomplete: compare names
the missing members and states no relation. The drain
comparison reads the same way: a pack's drain against the sum
of its members' drains, from pack-drain rows recorded in this
record; the singles corpus's historical drain figures live in
skills.jsonl's notes and are not machine-summed — compare says
so rather than reaching into prose.

The fixed probe set v1 (the drain measure's unrelated task,
constructed by the attach-and-verify-mcp batch and named on
PR #711 as the series' fixed set) is carried below as data:
a 14-row CSV of harbour arrivals (vessel, port, day, tonnes,
crew) and four exact-answer questions. `probe --out DIR`
writes the set for a batch; the ground truth is derivable from
the CSV and the module asserts it on every probe write.

Usage:
  packrecord.py add --pack P --pack-version N --fixture F \
      --arm with-pack|without-pack|singles [--member OP] \
      --configuration NAME [--modifications JSON] \
      --completion complete|partial|failed \
      --gameright-version V --provenance TEXT \
      [--route local|cloud|web] [--agent-id A] [--model M] \
      [--input-tokens N] [--output-tokens N] [--total-tokens N] \
      [--tool-calls N] [--reads N] [--steps N] \
      [--graded-scored N --graded-of N] [--steering N] \
      [--stops N] [--downstream TEXT] [--interactions JSON] \
      [--instrument NAME] [--date D] [--notes T]
  packrecord.py drain --subject NAME --subject-kind pack|skill \
      [--pack-version N] --configuration NAME \
      [--modifications JSON] --arm resident|absent \
      --gameright-version V --provenance TEXT [token/step/grade
      flags as in add] [--bleed JSON]
  packrecord.py compare --pack P --fixture F --configuration NAME
  packrecord.py probe --out DIR
  packrecord.py render    regenerate results/PACKS-SUMMARY.md
"""
from __future__ import annotations
from .cli import main  # noqa: F401
from .compare import (
    DIMENSIONS,  # noqa: F401
    RELATION_TOLERANCE,  # noqa: F401
    cmd_compare,  # noqa: F401
    compare_rows,  # noqa: F401
)
from .drain import (
    PROBE_SET_V1,  # noqa: F401
    cmd_drain,  # noqa: F401
    cmd_probe,  # noqa: F401
    probe_ground_truth,  # noqa: F401
)
from .render import (
    cmd_render,  # noqa: F401
    render_summary,  # noqa: F401
)
from .rows import (
    ARMS,  # noqa: F401
    BLEED_CLASSES,  # noqa: F401
    COMPLETIONS,  # noqa: F401
    DRAIN_ARMS,  # noqa: F401
    INTERACTION_CLASSES,  # noqa: F401
    RESULTS,  # noqa: F401
    ROUTES,  # noqa: F401
    ROWS_FILE,  # noqa: F401
    SUMMARY_FILE,  # noqa: F401
    UNMODIFIED,  # noqa: F401
    cmd_add,  # noqa: F401
)
from .rows import _load  # noqa: F401
