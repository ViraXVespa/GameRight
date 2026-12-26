"""Shared ``gameright setup ci`` fixtures, kept importable as ``test_cisetup``.

The tests that lived here are split flat into ``test_cisetup_<n>.py``;
the fixtures themselves live in ``cisetupkit.py`` and are re-exported
here so the sibling modules that import them keep working.
"""
from cisetupkit import *  # noqa: F401,F403
