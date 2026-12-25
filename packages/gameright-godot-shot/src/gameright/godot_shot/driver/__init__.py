"""Driving Godot: preflight, the import-on-demand pass, the run
itself (with its run log), and the capture / flow command handlers
on top of that machinery."""
from __future__ import annotations
import shutil
from .capture import capture  # noqa: F401
from .flow import flow  # noqa: F401
from .preflight import (
    _absent_ref_notes,  # noqa: F401
    _ensure_imported,  # noqa: F401
    _needs_import,  # noqa: F401
    _preflight,  # noqa: F401
    _run_godot,  # noqa: F401
)
from .runlog import (
    JOB,  # noqa: F401
    _log_dir,  # noqa: F401
    _write_run_log,  # noqa: F401
)
