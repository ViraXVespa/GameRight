from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .verdicts_name import _fail_step, _prove_toolset
from .run_cases import _run_cases
from .landing_half import _run_umbrella


def _run_prove(
    root: Path,
    record: dict,
    step: dict,
    moment: datetime,
    inputs: dict,
    *,
    registry,
    judge,
    timeout: int,
    toolset: dict | None,
    attempt: int = 1,
) -> tuple[str, list[str], dict, dict]:
    binding = step["impl"]
    tools = toolset
    if tools is None:
        tools, problem = _prove_toolset()
        if tools is None:
            return _fail_step(
                root, record, step, moment, problem, inputs,
                attempt=attempt,
            )
    if binding == "prove-umbrella":
        return _run_umbrella(
            root, record, step, moment, inputs, tools,
            registry=registry, timeout=timeout, attempt=attempt,
        )
    return _run_cases(
        root, record, step, moment, inputs, tools,
        registry=registry, judge=judge, timeout=timeout,
        attempt=attempt,
    )
