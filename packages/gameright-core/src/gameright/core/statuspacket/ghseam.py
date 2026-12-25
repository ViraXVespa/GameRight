"""The gh seam of the status packet: one lookup point for
``_gh_on_path`` so a test can stand in for it once, as it
could when the packet was one module."""
from __future__ import annotations

from .. import found


def _gh_on_path() -> bool:
    return found._gh_on_path()
