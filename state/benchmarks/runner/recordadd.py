#!/usr/bin/env python3
"""Record one benchmark result row.

cmd_add builds the row for a setup or run record from the parsed
arguments and appends it to results.jsonl — one JSON object per
line, keys sorted, the format the module docstring in record.py
specifies. Validation of the arguments happens earlier
(recordvalidate.validate_add_args); this module only records.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_RUNNER_DIR = str(_Path(__file__).resolve().parent)
if _RUNNER_DIR not in _sys.path:
    _sys.path.insert(0, _RUNNER_DIR)
import staterows  # noqa: E402

import json
from datetime import date as date_cls

def cmd_add(args, results) -> int:
    total = args.total_tokens
    if total is None:
        total = args.input_tokens + args.output_tokens
    row = {
        "kind": args.kind,
        "subject": args.subject,
        "agent_id": args.agent_id,
        "model": args.model,
        "input_tokens": args.input_tokens,
        "output_tokens": args.output_tokens,
        "total_tokens": total,
        "tool_calls": args.tool_calls,
        "turns": args.turns,
        "duration_seconds": args.duration_seconds,
        "gameright_version": args.gameright_version,
        "env_godot": args.env_godot,
        "date": args.date or date_cls.today().isoformat(),
        "notes": args.notes or "",
        "instrument": args.instrument,
    }
    if args.kind == "setup":
        row["tier"] = args.tier
        row["prompt_sha256"] = args.prompt_sha256
    else:
        row["arm"] = args.arm
        if args.battery:
            row["battery"] = args.battery
        row["run"] = args.run
        row["prompt"] = args.prompt
        row["success"] = args.success == "yes"
        row["prompt_sha256"] = args.prompt_sha256
        row["env_cli"] = args.env_cli
        row["env_mcp"] = args.env_mcp
        mechanism = getattr(args, "env_mcp_mechanism", None)
        if mechanism:
            row["env_mcp_mechanism"] = mechanism
        evidence = getattr(args, "env_mcp_evidence", None)
        if evidence:
            # Validated as a bundle by recordvalidate; stored as
            # the object itself so the record holds the evidence,
            # not a string quoting it (issue #480).
            row["env_mcp_evidence"] = json.loads(evidence)
        # The contamination verdict (issue #673): a campaign row
        # carries it as a field, the reason named beside it —
        # a failed verdict marks the row unquotable as a
        # property of the row, readable by anyone consuming it.
        # Rows recorded outside the campaign derivation carry
        # no verdict and are not rewritten.
        isolation = getattr(args, "isolation", None)
        if isolation:
            row["isolation"] = isolation
            reason = getattr(args, "isolation_reason", None)
            if reason:
                row["isolation_reason"] = reason
        row["drift"] = args.drift or "none"
    results.parent.mkdir(parents=True, exist_ok=True)
    try:
        staterows.append(results, row)
    except staterows.StateRowsError as exc:
        _die(str(exc))
    print(f"record: appended {args.kind} row for {args.subject} "
          f"(total_tokens={total})")
    return 0
