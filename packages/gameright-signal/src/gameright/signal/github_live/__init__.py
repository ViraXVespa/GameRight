"""The GitHub adapter's live source (plan §3.1): GitHub read
through the ``gh`` CLI, in ``sources/`` records — populating
the fields the derivations read (mergeable, the checks rollup
word, review comments), re-reading the board on every call: a
poll source that caches would diff against its own memory, not
the board.

Split from githubadapter.py at the file cap: the live source is
the joint its module docstring already names as separable (it
retires into the reconciler's live source when that source
populates the same fields; the overlap is named on #952).
"""
from __future__ import annotations
from .pulls import MERGED_ENRICH_WINDOW_SECONDS  # noqa: F401
from .source import (
    GhCliSource,  # noqa: F401
    _subprocess_runner,  # noqa: F401
)

from ..github_checks import checks_state  # noqa: F401 - the rollup
# vocabulary stands in github_checks/ (split at the file cap,
# GR #957); it is re-exported here, the namespace its consumers
# already read it through.
