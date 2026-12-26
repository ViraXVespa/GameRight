from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry
from .gates import _register_gates
from .gdformat import _register_gdformat
from .hygiene import _register_hygiene, register_chunk_finish, register_release
from .script_cap import _register_script_cap


def register(registry: Registry) -> None:
    _register_script_cap(registry)
    _register_gates(registry)
    _register_hygiene(registry)
    register_chunk_finish(registry)
    register_release(registry)
    _register_gdformat(registry)
