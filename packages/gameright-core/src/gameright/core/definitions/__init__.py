"""Core's own command definitions: ``doc changelog``, ``prove deps``, ``doc mcp``, ``doc mcp-fresh``, ``doc mcp-verify``, ``doc mcp-providers``, ``setup ci``, ``setup merge-driver``, ``setup generate``, ``setup merge-render``, ``setup consolidate``, ``setup starter``, ``status packet``, ``status report``, ``status populate``, ``status generate``, ``status bullets-gather``, ``status active-check``, ``status mechanism-check``, ``status claims-check``, ``status claim``, ``status claims-sweep``, ``status claims-event``, ``status issue-sort``, ``status issue-event``, ``status issue-route``, ``status closure-sweep``, ``status gauges-check``, ``status receipts-check``, ``status receipts-draft``, ``status gates-check``, ``status gate-check``, ``status stop-check``, ``status figures-check``, ``status source-check``, ``status rows-check``, ``status dispatch``, ``status dispatch-check``, ``status signal``, ``status verify-check``, ``status pr-verify``, ``status pr-submit``, ``status landing-receipt``, ``status record-append``, ``status seat-span``, ``status seat-table``, ``status pr-sweep``, ``status decisions-check``, ``status scripture-check``, ``status lag-check``, ``status landing-check``, ``status orient``, ``status friction-scrape``, ``flow check``, ``flow steps``, ``flow gather``, ``flow understand``, ``flow implement``, ``flow prove``, ``flow review``, ``watch register``, ``watch unregister``, ``watch list``, ``watch verdict``, ``watch reconcile``, ``watch reconcile-act``, ``watch reconcile-course``, ``watch label-check``, ``watch queue``, ``watch serve``, ``sweep surface``, ``sweep retire-verify``, ``sweep retire-act``, ``sweep retire-restore``, ``sweep read-back``, ``sweep stale``.

The registry is federated (see ``registry.load_registry``): toolsets
register through the ``gameright.commands`` entry point, but these
commands are core's own — their handlers live in this package
(``changelog``, ``deps``, ``mcp``, ``cisetup``, ``starter``, ``statuspacket`` and ``statusreport``), they are the load-bearing mechanics every
consumer repo needs, and they must work with nothing but gameright-core
installed. Core registers them itself, before any discovered provider.
The ``setup``, ``status`` and ``flow`` groups are core's own too, so core registers
their ``about`` commands itself (no toolset provider carries them).

The modules compose by discovery (GR #2207's ledger, entry 7;
GR #2460): every module in this folder exposing ``register`` is
composed in module-name order at register time, so a landing that
adds a module edits no file here — the hand-kept import-and-call
chain this module once carried retired with that build.

This module also carries the one handler every group shares:
``about``, which describes its group and lists the group's commands
*from the registry*, so what the user sees at runtime is the same data
the MCP list and the catalog are generated from. It lives in core —
not in any one toolset — because every toolset needs it; a provider
registers its group's ``about`` through ``register_about`` below.
"""

from __future__ import annotations

from ..registry import Registry, module_registrars

from .about import (
    about as about,  # noqa: F401
    register_about as register_about,  # noqa: F401
)


def register(registry: Registry) -> None:
    for module_register in module_registrars(__package__):
        module_register(registry)
