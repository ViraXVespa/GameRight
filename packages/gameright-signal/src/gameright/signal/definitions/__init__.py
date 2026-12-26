"""The signal group's command definitions.

This package registers through the ``gameright.commands`` entry
point (see this package's pyproject) — core discovers and merges
these definitions with every other installed provider; nothing here
is imported by core, and an install without this distribution has
no signal group. That is the module's excludability, in the
registry's own mechanism.
"""
from __future__ import annotations
from gameright.core.definitions import register_about
from .entry import register  # noqa: F401
from .standup import HANDLERS  # noqa: F401
