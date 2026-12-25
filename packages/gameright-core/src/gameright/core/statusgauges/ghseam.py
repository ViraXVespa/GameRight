"""The gh seam of the gauges read: one lookup point for
``_gh_json`` and ``_gh_on_path`` so a test can stand in for
them once, as it could when the gauges were one module."""
from __future__ import annotations

from ..statuspacket import _gh_json as _packet_gh_json
from ..statuspacket import _gh_on_path as _packet_gh_on_path


def _gh_json(*args, **kwargs):
    return _packet_gh_json(*args, **kwargs)


def _gh_on_path() -> bool:
    return _packet_gh_on_path()
