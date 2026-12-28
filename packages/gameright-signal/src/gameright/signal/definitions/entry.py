from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry
from .standup import _register_0
from .populate import _register_1
from .movement import _register_2
from .board import _register_3
from .measures import _register_4
from .queues import _register_5
from .grokbot import _register_6
from .surface import _register_7


def register(registry: Registry) -> None:
    _register_0(registry)
    _register_1(registry)
    _register_2(registry)
    _register_3(registry)
    _register_4(registry)
    _register_5(registry)
    _register_6(registry)
    _register_7(registry)
