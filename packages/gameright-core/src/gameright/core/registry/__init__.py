"""The command registry: every GameRight command is defined exactly once.

A definition carries the command's name, phase group, one-line help, its
arguments, a handler path (``"module:function"``, resolved lazily at
dispatch time), and its declared posture (``registry.posture``). The CLI parser, the MCP tool list, the catalog, and the
job index are all generated from these definitions — see ``generate/``
— so the surfaces can never drift apart.

The registry is *federated*: core registers its own definitions (see
``definitions.py``) and then discovers every other provider through the
``gameright.commands`` entry-point group — each installed toolset
distribution declares a ``register(registry)`` callable there, exactly
the way a third-party toolset would. Core never imports a toolset.

Handlers are referenced by path, not imported, so importing this module (as
the generators do) never pulls in handler dependencies.
"""
from __future__ import annotations
from .groups import (
    GROUPS,  # noqa: F401
    GROUP_NAMES,  # noqa: F401
    GROUP_PROVIDERS,  # noqa: F401
    group_provider,  # noqa: F401
)
from .model import (
    ARG_KINDS,  # noqa: F401
    ARG_TYPES,  # noqa: F401
    Arg,  # noqa: F401
    Command,  # noqa: F401
    Context,  # noqa: F401
    ENTRY_POINT_GROUP,  # noqa: F401
    Registry,  # noqa: F401
    _provider_registrars,  # noqa: F401
    module_registrars,  # noqa: F401
    load_registry,  # noqa: F401
)
from .posture import (
    ACTION_DRY_FORM,  # noqa: F401
    DEFERRED,  # noqa: F401
    DRY,  # noqa: F401
    DRY_FORM,  # noqa: F401
    GATE,  # noqa: F401
    HANDLER,  # noqa: F401
    NO_SAVE,  # noqa: F401
    READ,  # noqa: F401
    READ_FORM,  # noqa: F401
    SAVE_FORM,  # noqa: F401
    STAND_DOWN,  # noqa: F401
    Entry,  # noqa: F401
    flag,  # noqa: F401
    handler_wired,  # noqa: F401
    read_form,  # noqa: F401
    stand_down,  # noqa: F401
    value,  # noqa: F401
)
