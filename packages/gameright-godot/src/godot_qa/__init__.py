"""godot-qa: standalone GDScript hygiene checkers for Godot projects.

Extracted from WhatDwellsBelow's demo tooling (tools/lib/lint) as the
"godot-qa kit" the tools audit slated: read-only checkers that any
Godot project can run, with no dependency on the gameright CLI or on the
project's own tooling. Standard library only.

    from godot_qa import checkers
    report = checkers.get("dupes").run(Path("path/to/project"))
    report = checkers.get("unused").run(Path("path/to/project"))

Or from the command line: `godot-qa dupes --root DIR`,
`godot-qa unused --root DIR`, `python -m godot_qa all --root DIR`.
"""
from __future__ import annotations

from . import checkers
from .model import Checker, Report

__version__ = "0.1.3"
__all__ = ["checkers", "Checker", "Report", "__version__"]
