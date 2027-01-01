from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_RUNNER_DIR = str(_Path(__file__).resolve().parents[1])
if _RUNNER_DIR not in _sys.path:
    _sys.path.insert(0, _RUNNER_DIR)
import staterows  # noqa: E402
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
    try:
        return staterows.load(results)
    except staterows.StateRowsError as exc:
        _die(str(exc))
