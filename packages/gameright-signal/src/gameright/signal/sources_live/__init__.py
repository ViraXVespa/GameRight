"""The live sources (plan §3.1, §3.2): the real reads behind the
source interfaces in ``sources.py`` — GitHub through the ``gh``
CLI, the GPU queue through a deployment-configured command.

Split from sources.py at the file cap: the record shapes and the
fixtures are one joint (the scripted world's vocabulary), the
live reads another (every call reads the system of record as it
stands; nothing here caches a copy of the world).
"""
from __future__ import annotations
from .board_acts import GhBoardActs  # noqa: F401
from .github import (
    GhGitHubSource,  # noqa: F401
    _gh_json,  # noqa: F401
)
from .queue_gates import (
    CommandQueueSource,  # noqa: F401
    parse_gates_registry,  # noqa: F401
)
