"""The command registry: every GameRight command is defined exactly once.

A definition carries the command's name, phase group, one-line help, its
arguments, and a handler path (``"module:function"``, resolved lazily at
dispatch time). The CLI parser, the MCP tool list, and the catalog document
are all generated from these definitions — see ``generate.py`` — so the
three surfaces can never drift apart.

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
    load_registry,  # noqa: F401
)
