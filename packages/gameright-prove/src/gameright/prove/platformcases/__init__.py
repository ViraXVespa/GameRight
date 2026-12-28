"""The platform sweep (GR #2291): ``gameright prove platform``.

A tree declares its platform cases in ``design/platform_cases.yaml``.
The sweep runs the cases that apply to the running platform, outside
the per-change prove path. A case runs a command line or a list of
unittest modules; the modules it lists leave the suite runners.
"""
from __future__ import annotations

from .command import platform_cmd  # noqa: F401
from .declare import PlatformCase, load_platform_cases  # noqa: F401
from .run import run_platform  # noqa: F401
