"""Shared ``gameright setup ci`` step readers, kept importable as ``test_cisetup_steps``.

The split tests that lived in the companion module were cut under
#2028: they had no true catch, and a kept family already invokes the
same product calls. The readers themselves live in ``cisetupstepskit.py``
and are re-exported here so the sibling modules that import them keep working.
"""
from cisetupstepskit import *  # noqa: F401,F403
