"""The Godot toolset's command definitions, one module per phase group.

Each module exposes ``register(registry)`` and is plugged into
gameright-core's federated registry through the ``gameright.commands``
entry points declared in this package's pyproject — the same
mechanism any third-party toolset uses. Core never imports these
modules directly; it discovers them from the installed
distributions' metadata.

The one handler every group shares, ``about``, lives in
``gameright.core.definitions`` (with the ``register_about`` helper the
modules here call): it is core's, because every toolset needs it.
"""
