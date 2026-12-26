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
from .addargs import validate_add_args  # noqa: F401
from .vocabulary import (
    ARMS,  # noqa: F401
    ARM_OF_TIER,  # noqa: F401
    BATTERIES,  # noqa: F401
    BOOT_ARMS,  # noqa: F401
    MIN_RUNS_FOR_HEADLINE,  # noqa: F401
    PROMPTS,  # noqa: F401
    PROMPT_LABELS,  # noqa: F401
    TIERS,  # noqa: F401
    load_rows,  # noqa: F401
)
