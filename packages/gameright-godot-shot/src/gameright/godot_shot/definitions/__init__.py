"""The shot group's command definitions.

One module per phase group, registered through the ``gameright.commands``
entry point (see this package's pyproject) — core discovers and merges them
with every other installed provider; nothing here is imported by core."""
from __future__ import annotations
from gameright.core.definitions import register_about
from .capture import shot_root_arg  # noqa: F401
from .register import register  # noqa: F401
