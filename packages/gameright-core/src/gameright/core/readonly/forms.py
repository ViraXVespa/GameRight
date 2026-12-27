"""The read-only posture's entry forms, re-exported.

The Entry vocabulary moved to ``registry.posture`` (issue
#2237), where a command definition declares its posture without
pulling this package into its load; this module keeps the
posture's own names for the names' standing readers. The acting
commands' stated forms themselves stand on the definitions —
reads are mcp.ACCESS's "read" set, read mechanically (see the
readonly module's docstring).
"""
from __future__ import annotations

from ..registry.posture import (
    ACTION_DRY_FORM as ACTION_DRY_FORM,  # noqa: F401
    DEFERRED as DEFERRED,  # noqa: F401
    DRY_FORM as DRY_FORM,  # noqa: F401
    GATE as GATE,  # noqa: F401
    HANDLER as HANDLER,  # noqa: F401
    READ as READ,  # noqa: F401
    READ_FORM as READ_FORM,  # noqa: F401
    SAVE_FORM as SAVE_FORM,  # noqa: F401
    STAND_DOWN as STAND_DOWN,  # noqa: F401
    Entry as Entry,  # noqa: F401
    handler_wired as _handler,  # noqa: F401
    read_form as _form,  # noqa: F401
    stand_down as _down,  # noqa: F401
)
from ..registry.posture import ACTION_DRY_FORM as _ACTION_DRY_FORM  # noqa: F401
from ..registry.posture import DRY as _DRY  # noqa: F401
from ..registry.posture import DRY_FORM as _DRY_FORM  # noqa: F401
from ..registry.posture import NO_SAVE as _NO_SAVE  # noqa: F401
from ..registry.posture import SAVE_FORM as _SAVE_FORM  # noqa: F401
