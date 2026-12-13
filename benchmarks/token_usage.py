#!/usr/bin/env python3
"""Turn `grok usage <session-id>` into a benchmark row fragment.

The protocol's input column is tokens processed, including context
re-reads (../README.md, "The measurement source" and "The instrument
is named"). `grok usage` reports that figure as session.inputTokens,
which already includes cachedReadTokens. Output is session.outputTokens.
Total is session.totalTokens.

The headless `--output-format json` object uses input_tokens for the
uncached portion only. This script refuses that shape, so those
figures cannot be written into the protocol's input column.

Stdout on success is one JSON object: input_tokens, output_tokens,
total_tokens, instrument ("grok-usage"), and, when `grok usage`
reports them, model and turns. tool_calls and duration_seconds are
omitted. modelCalls counts model rounds, not tool calls, and the
command does not report wall-clock. The recorder stores an omitted
field as null rather than an invented number.

Exit 1, with the reason on stderr and no row on stdout, when the
command fails, the payload has no session totals, the grok-usage
keys are missing, or totalTokens is not inputTokens + outputTokens.

Usage:
  token_usage.py SESSION_ID
  token_usage.py --usage-json FILE   # a saved `grok usage` payload
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

INSTRUMENT = "grok-usage"


def _fail(msg: str) -> int:
    print(f"token_usage: FAIL: {msg}", file=sys.stderr)
    return 1


def _integer(session: dict, key: str) -> int:
    value = session.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"session.{key} is not an integer")
    if value < 0:
        raise ValueError(f"session.{key} is negative")
    return value


def row_from_usage(payload: dict) -> dict:
    """Map one `grok usage` JSON payload onto the protocol's token fields.

    Raises ValueError when the payload is not that shape or the
    totals do not add up. Never subtracts cached reads from input.
    """
    if not isinstance(payload, dict):
        raise ValueError("grok usage output is not a JSON object")
    session = payload.get("session")
    if not isinstance(session, dict):
        raise ValueError(
            "grok usage output has no session totals — nothing to record")
    if "inputTokens" not in session:
        usage = payload.get("usage")
        headless = (
            "input_tokens" in session
            or (isinstance(usage, dict) and "input_tokens" in usage)
        )
        if headless:
            raise ValueError(
                "this payload uses input_tokens, the headless uncached "
                "count — grok-usage rows need session.inputTokens from "
                "`grok usage`")
        raise ValueError(
            "grok usage session totals have no inputTokens — "
            "nothing to record")
    input_tokens = _integer(session, "inputTokens")
    output_tokens = _integer(session, "outputTokens")
    total_tokens = _integer(session, "totalTokens")
    if input_tokens + output_tokens != total_tokens:
        raise ValueError(
            "session.totalTokens is not inputTokens + outputTokens "
            f"({input_tokens} + {output_tokens} != {total_tokens})")
    if total_tokens == 0:
        raise ValueError(
            "grok usage recorded no tokens — nothing to record")
    row = {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "instrument": INSTRUMENT,
    }
    model = session.get("primaryModelId")
    if isinstance(model, str) and model:
        row["model"] = model
    turns = session.get("turnCount")
    if isinstance(turns, int) and not isinstance(turns, bool) and turns >= 0:
        row["turns"] = turns
    return row


def _run_grok_usage(session_id: str) -> dict:
    proc = subprocess.run(
        ["grok", "usage", session_id],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise ValueError(detail or f"grok usage exited {proc.returncode}")
    try:
        payload = json.loads(proc.stdout)
    except ValueError as exc:
        raise ValueError(f"grok usage did not return JSON ({exc})") from exc
    if not isinstance(payload, dict):
        raise ValueError("grok usage output is not a JSON object")
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session_id", nargs="?")
    parser.add_argument(
        "--usage-json", type=Path, default=None,
        help="read a saved `grok usage` JSON payload instead of "
             "invoking grok",
    )
    args = parser.parse_args(argv)
    if bool(args.usage_json) == bool(args.session_id):
        return _fail("pass a session id or --usage-json, not both")
    try:
        if args.usage_json:
            payload = json.loads(
                args.usage_json.read_text(encoding="utf-8"))
        else:
            payload = _run_grok_usage(args.session_id)
        row = row_from_usage(payload)
    except (OSError, ValueError) as exc:
        return _fail(str(exc))
    json.dump(row, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
