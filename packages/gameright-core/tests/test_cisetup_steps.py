"""Shared ``gameright setup ci`` step readers, kept importable as ``test_cisetup_steps``.

The tests that lived here are split flat into ``test_cisetup_steps_1.py``;
the readers themselves live in ``cisetupstepskit.py`` and are re-exported
here so the sibling modules that import them keep working.
"""
from cisetupstepskit import *  # noqa: F401,F403
