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
