#!/usr/bin/env python3
"""Validate the benchmark record and the recorder's arguments.

The record's vocabulary (the arms, tiers, prompts and batteries a
row may name) lives here with the rules that enforce it: reading
results.jsonl refuses a corrupt line in plain words rather than
letting it poison a render, and validate_add_args refuses an add
whose fields contradict the record's contracts before anything is
appended. record.py binds the paths and the argument parser; this
module is the rules.
"""

from __future__ import annotations

import json
import sys

ARMS = ("without", "with-simple", "with-full")
BOOT_ARMS = ("without", "with-boot")
BATTERIES = ("boot-context",)
TIERS = ("simple", "full")
PROMPTS = ("a", "b")
PROMPT_LABELS = {"a": "Prompt A — direct", "b": "Prompt B — loose"}
ARM_OF_TIER = {"simple": "with-simple", "full": "with-full"}
MIN_RUNS_FOR_HEADLINE = 3


def _die(msg: str) -> None:
    print(f"record: FAIL: {msg}", file=sys.stderr)
    raise SystemExit(1)


def load_rows(results) -> list[dict]:
    if not results.is_file():
        return []
    try:
        text = results.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        _die(f"results record {results} is not readable: {exc}")
    rows = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            _die(f"results record {results} line {lineno} is not valid "
                 "JSON — fix or remove that line and re-run")
        if not isinstance(row, dict):
            _die(f"results record {results} line {lineno} is not a JSON "
                 "object — fix or remove that line and re-run")
        rows.append(row)
    return rows


def validate_add_args(parser, args) -> None:
    """The add command's argument rules: required fields per
    record kind, non-negative counts, battery/arm shape, and the
    recorded environment matching the arm's contract. Refusals
    go through parser.error, exactly as they did inline in
    main()."""
    for name in ("input_tokens", "output_tokens", "total_tokens",
                 "duration_seconds"):
        value = getattr(args, name)
        if value is not None and value < 0:
            parser.error(f"--{name.replace('_', '-')} must not be "
                         f"negative (got {value})")
    # The token counter is named on the row (#188 ruling, 2026-12-13).
    # Rows already in the record predate the field and are not
    # rewritten; a new row that omits it would pool into whatever
    # counter the summary assumed.
    if not getattr(args, "instrument", None):
        parser.error("rows require --instrument, the token counter "
                     "that produced the figures (named on the row)")
    if args.kind == "setup" and (not args.tier or not args.prompt_sha256):
        parser.error("setup rows require --tier and --prompt-sha256")
    if args.kind == "run":
        if (not args.arm or args.run is None or not args.prompt
                or not args.success or not args.prompt_sha256
                or not args.env_cli or not args.env_mcp):
            parser.error("run rows require --arm, --run, --prompt, "
                         "--success, --prompt-sha256, --env-cli and "
                         "--env-mcp")
        # Battery rows and job rows are different shapes: a
        # boot-context battery runs the BOOT_ARMS pair only, and
        # the with-boot arm exists only inside a battery row.
        if args.battery and args.arm not in BOOT_ARMS:
            parser.error(
                f"--battery {args.battery} runs arms {BOOT_ARMS}, "
                f"got arm {args.arm}")
        if args.arm == "with-boot" and not args.battery:
            parser.error("arm with-boot requires --battery "
                         "boot-context (it is a battery arm, not a "
                         "job-matrix arm)")
        # The recorded environment must match the arm's contract
        # (README: Environment control). A contradicting row is a
        # contaminated or invalid run — re-run it, don't record it.
        # With-arm exception: env_mcp "unavailable" — a runtime
        # with no MCP attach mechanism at all records the limitation
        # instead of claiming a verification it could not perform.
        # WITHOUT still requires a verified absence.
        if args.arm == "without":
            env_ok = (args.env_cli, args.env_mcp) == ("absent", "absent")
            expected = "env_cli=absent, env_mcp=absent"
        else:
            env_ok = (args.env_cli == "present"
                      and args.env_mcp in ("verified", "unavailable"))
            expected = ("env_cli=present, env_mcp=verified "
                        "(or unavailable — a runtime with no MCP "
                        "attach mechanism)")
        if not env_ok:
            parser.error(
                f"environment mismatch for arm {args.arm}: expected "
                f"{expected}, got env_cli={args.env_cli}, "
                f"env_mcp={args.env_mcp} — this run is invalid and "
                "must be re-run, not recorded")
        # A verified row names its attach mechanism (#188 ruling,
        # 2026-12-13: verified = the server attached to the
        # session, its tools discoverable in the session's MCP
        # catalog, and calls dispatched by the harness to the
        # server with a successful round-trip as evidence).
        # Mechanisms are disclosed, never silently pooled — the
        # same rule the instrument field applies to counters — so
        # the mechanism is required exactly when there is an
        # attach to name, and refused otherwise.
        mechanism = getattr(args, "env_mcp_mechanism", None)
        if args.env_mcp == "verified" and not mechanism:
            parser.error(
                "env_mcp verified requires --env-mcp-mechanism, "
                "the attach mechanism named on the row (mechanisms "
                "are disclosed, never silently pooled)")
        if mechanism and args.env_mcp != "verified":
            parser.error(
                "--env-mcp-mechanism names how a verified attach "
                "happened; it is recorded only with "
                "--env-mcp verified")
