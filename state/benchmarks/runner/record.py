#!/usr/bin/env python3
"""Record benchmark results and render the summary.

The results record's home is the State schema's rows in the
design database (GR #3068) — the recorders write and read
through staterows, which carries the standing-directory rule:
rows at the recorders' own results directory, the JSONL file
form at a caller-named directory. The rows themselves are one
JSON object per line in the files' form, two record kinds:

  setup  {"kind": "setup", "subject", "tier" (simple|full), "agent_id",
          "model", "input_tokens", "output_tokens", "total_tokens",
          "tool_calls", "turns", "duration_seconds", "gameright_version",
          "env_godot", "prompt_sha256", "date", "instrument", "notes"}
  run    {"kind": "run", "subject", "arm" (without|with-simple|with-full,
          or with-boot for a boot-context battery subject), "battery"
          ("boot-context" on boot-battery rows, absent on job rows),
          "run", "prompt" ("a" = direct | "b" = loose), "agent_id",
          "model", "input_tokens", "output_tokens", "total_tokens",
          "tool_calls", "turns", "duration_seconds", "success",
          "gameright_version",
          "env_godot" (the Godot version the host reported for
          this cell — the output of `godot --version` on the
          machine that ran it, flavour included; a recorded fact
          about the host, required on every row under the owner's
          ruling, 2026-12-13: the version is tracked in the
          benchmarks, never installed, pinned or staged by the
          suite as a setup step),
          "prompt_sha256" (the hash of the prompt text that ran),
          "env_cli" ("absent"|"present"),
          "env_mcp" ("absent"|"verified"|"unavailable") — the per-arm
          environment verified before the run (see ../README.md,
          Environment control); "verified" means the server attached
          to the session, its tools discoverable in the session's
          MCP catalog, and calls dispatched by the harness to the
          server with a successful round-trip as evidence (#188
          ruling, 2026-12-13); "unavailable" records a runtime with
          no MCP attach mechanism at all, so a with-arm run there
          exercises the CLI surface only,
          "env_mcp_mechanism" — the attach mechanism named on a
          "verified" row (for example "catalog search-and-dispatch");
          required when env_mcp is "verified", refused otherwise —
          mechanisms are disclosed, never silently pooled,
          "env_mcp_evidence" — the attach evidence bundle on a
          "verified" row (issue #480): the JSON object
          `runner.py check-env` produces by probing the server —
          server command, catalog count, the dispatched call and
          its round-trip result — required when env_mcp is
          "verified", refused otherwise, and its mechanism must
          match "env_mcp_mechanism", so the record holds the
          evidence, not the operator's assertion,
          "drift" ("none" or a short description of out-of-scope work),
          "date", "instrument", "notes"}

Token numbers are facts the hub passes in; this script never invents
or fetches them. The counter that produced them is --instrument,
named on the row (see ../README.md, "The instrument is named").
total_tokens is input + output unless given explicitly.
duration_seconds is the session's wall-clock (spawn to completion, from
the same runtime records); --turns and --duration-seconds are optional
because a runtime may expose no trustworthy per-agent turn count —
an omitted field records as null rather than an invented number.

Usage:
  record.py add --kind setup --subject S --tier simple --agent-id A \
      --model M --input-tokens N --output-tokens N --tool-calls N \
      [--turns N] [--duration-seconds N] --gameright-version V \
      --env-godot V --instrument NAME \
      --prompt-sha256 H [--date D] [--notes T]
  record.py add --kind run --subject S --arm without --run 1 --prompt a \
      --agent-id A --model M --input-tokens N --output-tokens N \
      --tool-calls N [--turns N] [--duration-seconds N] \
      --success yes|no --gameright-version V --env-godot V \
      --instrument NAME \
      --prompt-sha256 H --env-cli absent|present \
      --env-mcp absent|verified|unavailable \
      [--env-mcp-mechanism NAME] [--env-mcp-evidence JSON] \
      [--drift "none"|"<description>"] [--date D] [--notes T]
  record.py render     regenerate results/SUMMARY.md from the record
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# The recorder's responsibilities live in sibling modules —
# recordadd (recording), recordrender (rendering), recordvalidate
# (validation) — split out under issue #309. Make them importable
# both when this file runs as a script and when the benchmark
# suites load it by path.
_RUNNER_DIR = str(Path(__file__).resolve().parent)
if _RUNNER_DIR not in sys.path:
    sys.path.insert(0, _RUNNER_DIR)

import staterows  # noqa: E402
import recordadd
import recordrender
from recordvalidate import (
    ARM_OF_TIER,
    ARMS,
    BATTERIES,
    BOOT_ARMS,
    MIN_RUNS_FOR_HEADLINE,
    PROMPTS,
    PROMPT_LABELS,
    TIERS,
    load_rows as _load_rows,
    validate_add_args,
)

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results" / "results.jsonl"
SUMMARY = HERE.parent / "results" / "SUMMARY.md"

# Names the pre-split module exposed, re-exported so consumers
# that load record.py by path keep working unchanged.
_median_field = recordrender._median_field
_version_key = recordrender._version_key
arm_godots = recordrender.arm_godots
arm_mechanisms = recordrender.arm_mechanisms
fmt = recordrender.fmt
godot_phrase = recordrender.godot_phrase
mechanism_phrase = recordrender.mechanism_phrase
row_godot = recordrender.row_godot
row_mechanism = recordrender.row_mechanism
group_by_version = recordrender.group_by_version
median_duration = recordrender.median_duration
median_input = recordrender.median_input
median_output = recordrender.median_output
median_total = recordrender.median_total
render_boot_subject = recordrender.render_boot_subject
render_subject = recordrender.render_subject
render_summary = recordrender.render_summary
run_stats = recordrender.run_stats
versions_newest_first = recordrender.versions_newest_first


def load_rows() -> list[dict]:
    """The record's rows, read and validated (recordvalidate)."""
    return _load_rows(RESULTS)


def cmd_add(args) -> int:
    """Append one row to the record (recordadd)."""
    return recordadd.cmd_add(args, RESULTS)


def cmd_render(_args) -> int:
    rows = load_rows()
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY.write_text(render_summary(rows), encoding="utf-8")
    print(f"record: rendered {SUMMARY} from {len(rows)} row(s), "
          f"read from {staterows.provenance()}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add")
    p.add_argument("--kind", required=True, choices=("setup", "run"))
    p.add_argument("--subject", required=True)
    p.add_argument("--tier", choices=TIERS)
    p.add_argument("--arm", choices=ARMS + ("with-boot",))
    p.add_argument("--battery", choices=BATTERIES, default=None,
                   help="run rows: the battery kind for battery subjects "
                        "(boot-context); job-matrix rows omit it")
    p.add_argument("--run", type=int)
    p.add_argument("--prompt", choices=PROMPTS)
    p.add_argument("--agent-id", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--input-tokens", type=int, required=True)
    p.add_argument("--output-tokens", type=int, required=True)
    p.add_argument("--total-tokens", type=int, default=None)
    p.add_argument("--tool-calls", type=int, required=True)
    p.add_argument("--turns", type=int, default=None)
    p.add_argument("--duration-seconds", type=int, default=None)
    p.add_argument("--success", choices=("yes", "no"))
    p.add_argument("--gameright-version", required=True)
    p.add_argument("--env-godot",
                   help="the Godot version the host reported for "
                        "this cell (the output of `godot --version` "
                        "on the machine that ran it), named on the "
                        "row (required on every row)")
    p.add_argument("--instrument",
                   help="the token counter that produced the "
                        "figures, named on the row (for example "
                        "grok-usage, or "
                        "muse:agent.agent_message_token_usage)")
    p.add_argument("--prompt-sha256")
    p.add_argument("--env-cli", choices=("absent", "present"))
    p.add_argument("--env-mcp", choices=("absent", "verified", "unavailable"))
    p.add_argument("--env-mcp-mechanism",
                   help="run rows: the MCP attach mechanism named on "
                        "the row (required with --env-mcp verified, "
                        "refused otherwise)")
    p.add_argument("--env-mcp-evidence",
                   help="run rows: the attach evidence bundle, the "
                        "JSON object `runner.py check-env` printed "
                        "(required with --env-mcp verified, refused "
                        "otherwise)")
    p.add_argument("--drift",
                   help='run rows: "none" or a short description of '
                        'out-of-scope work observed')
    p.add_argument("--date")
    p.add_argument("--notes")
    p.set_defaults(fn=cmd_add)

    p = sub.add_parser("render")
    p.set_defaults(fn=cmd_render)

    args = parser.parse_args()
    if args.command == "add":
        validate_add_args(parser, args)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
