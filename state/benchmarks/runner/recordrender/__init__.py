#!/usr/bin/env python3
"""Render the benchmark summary from the record.

Every figure in results/SUMMARY.md is computed here: the medians
(over successful runs only, grouped per GameRight version — never
blended across versions), the per-subject sections for job-matrix
subjects and boot-context battery subjects, and the summary text
itself. record.py's render command writes the text this module
builds; nothing here touches the filesystem.
"""
from __future__ import annotations
from .boot import render_boot_subject  # noqa: F401
from .figures import (
    NOT_POOLED,  # noqa: F401
    _median_field,  # noqa: F401
    _version_key,  # noqa: F401
    fmt,  # noqa: F401
    group_by_version,  # noqa: F401
    historical_line,  # noqa: F401
    median_duration,  # noqa: F401
    median_input,  # noqa: F401
    median_output,  # noqa: F401
    median_total,  # noqa: F401
    run_stats,  # noqa: F401
    versions_newest_first,  # noqa: F401
)
from .phrases import (
    arm_godots,  # noqa: F401
    arm_mechanisms,  # noqa: F401
    godot_phrase,  # noqa: F401
    instrument_groups,  # noqa: F401
    instrument_phrase,  # noqa: F401
    mechanism_phrase,  # noqa: F401
    row_godot,  # noqa: F401
    row_instrument,  # noqa: F401
    row_mechanism,  # noqa: F401
)
from .subjects import (
    render_subject,  # noqa: F401
    render_summary,  # noqa: F401
)
