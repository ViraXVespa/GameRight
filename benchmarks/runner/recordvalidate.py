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
    # The host's Godot version is a recorded fact on every row
    # (owner's ruling, 2026-12-13): whatever version the host
    # actually carries, read from the host at run time and named
    # on the row — never a version the suite installed, pinned
    # or staged. Rows already in the record predate the field
    # and are not rewritten; a new row that omits it would pool
    # runs across engine builds the summary cannot tell apart.
    if not getattr(args, "env_godot", None):
        parser.error("rows require --env-godot, the Godot version "
                     "the host reported for this cell (the output "
                     "of `godot --version` on the machine that ran "
                     "it, named on the row)")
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
        # A verified row also carries the attach evidence itself
        # (issue #480): the bundle `runner.py check-env` produces
        # by probing the server — server command, catalog result,
        # the dispatched call and its successful round-trip. A
        # verified claim the record cannot tell from a typed flag
        # is not recorded; the evidence is required exactly when
        # there is a verification to evidence, and refused
        # otherwise, like the mechanism it must agree with.
        raw_evidence = getattr(args, "env_mcp_evidence", None)
        if args.env_mcp == "verified" and not raw_evidence:
            parser.error(
                "env_mcp verified requires --env-mcp-evidence, "
                "the attach evidence bundle check-env produced "
                "(run `runner.py check-env` and record from its "
                "output — a verified row is evidenced, not "
                "asserted)")
        if raw_evidence and args.env_mcp != "verified":
            parser.error(
                "--env-mcp-evidence is the evidence of a verified "
                "attach; it is recorded only with "
                "--env-mcp verified")
        if raw_evidence:
            _validate_evidence(parser, raw_evidence, mechanism)


def _validate_evidence(parser, raw: str, mechanism) -> None:
    """The evidence bundle's own shape: a JSON object naming the
    server, a non-empty catalog, the surface shape the catalog
    showed, the dispatched call, a successful round-trip, and the
    same mechanism the row names. Anything less is not evidence
    of the corrected bar's three legs."""
    try:
        evidence = json.loads(raw)
    except ValueError:
        parser.error("--env-mcp-evidence is not valid JSON — "
                     "record the bundle check-env printed, "
                     "unedited")
        return
    if not isinstance(evidence, dict):
        parser.error("--env-mcp-evidence must be the JSON object "
                     "check-env printed")
        return
    if not evidence.get("server_command"):
        parser.error("attach evidence names no server command "
                     "(server_command) — record the bundle "
                     "check-env printed, unedited")
    count = evidence.get("catalog_count")
    if not isinstance(count, int) or isinstance(count, bool) \
            or count < 1:
        parser.error("attach evidence shows no discoverable "
                     "catalog (catalog_count) — record the bundle "
                     "check-env printed, unedited")
    if not evidence.get("call_tool"):
        parser.error("attach evidence names no dispatched call "
                     "(call_tool) — record the bundle check-env "
                     "printed, unedited")
    # The bundle names the surface shape it ran against (#524):
    # the probe derives it from the catalog it held, and a bundle
    # without it would pool rows across the flat and restored
    # eras the summary cannot tell apart — the #482 instrument
    # rule's shape, applied to the surface. Rows already in the
    # record predate the field and are not rewritten.
    shape = evidence.get("surface_shape")
    if shape not in ("flat", "roots-actions"):
        parser.error("attach evidence names no surface shape "
                     "(surface_shape) — record the bundle "
                     "check-env printed, unedited")
    elif shape == "roots-actions":
        if not evidence.get("call_op"):
            parser.error("attach evidence on the roots-actions "
                         "surface names no dispatched op "
                         "(call_op) — record the bundle "
                         "check-env printed, unedited")
        roots = evidence.get("surface_roots")
        if not isinstance(roots, list) or not roots:
            parser.error("attach evidence on the roots-actions "
                         "surface names no roots (surface_roots) "
                         "— record the bundle check-env printed, "
                         "unedited")
    if not evidence.get("call_result") \
            or not evidence.get("call_result_sha256"):
        parser.error("attach evidence shows no successful "
                     "round-trip (call_result and "
                     "call_result_sha256) — record the bundle "
                     "check-env printed, unedited")
    if evidence.get("mechanism") != mechanism:
        parser.error(
            "attach evidence names mechanism "
            f"{evidence.get('mechanism')!r} but the row names "
            f"{mechanism!r} — the evidence and the mechanism on "
            "a verified row must be the same attach")
