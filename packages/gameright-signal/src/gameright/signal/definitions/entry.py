"""The signal group's definitions composition.

The folder's modules compose by discovery (GR #2207's ledger,
entry 7; GR #2460): every module in this folder exposing
``register`` is composed in module-name order at register time,
so a landing that adds a module edits no file here — the
hand-kept ``_register_N`` import-and-call chain this module
once carried retired with that build. Each module's own
``register`` is its standing ``_register_N`` under the
composition name.
"""
from __future__ import annotations
from gameright.core.registry import Registry, module_registrars


def register(registry: Registry) -> None:
    for module_register in module_registrars(__package__, skip=("entry",)):
        module_register(registry)
