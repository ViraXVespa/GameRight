"""Core's own command definitions: ``doc changelog``, ``prove deps``, ``doc mcp``, ``doc mcp-fresh``, ``doc mcp-verify``, ``doc mcp-providers``, ``setup ci``, ``setup merge-driver``, ``setup generate``, ``setup merge-render``, ``setup consolidate``, ``setup starter``, ``status packet``, ``status report``, ``status populate``, ``status generate``, ``status bullets-gather``, ``status active-check``, ``status mechanism-check``, ``status claims-check``, ``status claim``, ``status claims-sweep``, ``status claims-event``, ``status issue-sort``, ``status issue-event``, ``status issue-route``, ``status closure-sweep``, ``status gauges-check``, ``status receipts-check``, ``status receipts-draft``, ``status gates-check``, ``status gate-check``, ``status figures-check``, ``status source-check``, ``status rows-check``, ``status dispatch``, ``status dispatch-check``, ``status signal``, ``status verify-check``, ``status pr-verify``, ``status landing-receipt``, ``status record-append``, ``status seat-span``, ``status seat-table``, ``status pr-sweep``, ``status decisions-check``, ``status scripture-check``, ``status lag-check``, ``status landing-check``, ``status orient``, ``status friction-scrape``, ``flow check``, ``flow steps``, ``flow gather``, ``flow understand``, ``flow implement``, ``flow prove``, ``flow review``, ``watch register``, ``watch unregister``, ``watch list``, ``watch verdict``, ``watch reconcile``, ``watch reconcile-act``, ``watch reconcile-course``, ``watch label-check``, ``watch queue``, ``watch serve``, ``sweep surface``, ``sweep retire-verify``, ``sweep retire-act``, ``sweep retire-restore``, ``sweep read-back``, ``sweep stale``.

The registry is federated (see ``registry.load_registry``): toolsets
register through the ``gameright.commands`` entry point, but these
commands are core's own — their handlers live in this package
(``changelog``, ``deps``, ``mcp``, ``cisetup``, ``starter``, ``statuspacket`` and ``statusreport``), they are the load-bearing mechanics every
consumer repo needs, and they must work with nothing but gameright-core
installed. Core registers them itself, before any discovered provider.
The ``setup``, ``status`` and ``flow`` groups are core's own too, so core registers
their ``about`` commands itself (no toolset provider carries them).

This module also carries the one handler every group shares:
``about``, which describes its group and lists the group's commands
*from the registry*, so what the user sees at runtime is the same data
the MCP list and the catalog are generated from. It lives in core —
not in any one toolset — because every toolset needs it; a provider
registers its group's ``about`` through ``register_about`` below.
"""

from __future__ import annotations

from ..registry import Registry

from .about import (
    about as about,  # noqa: F401
    register_about as register_about,  # noqa: F401
)
from .setup_about import register_setup_about
from .setup_verify import register_setup_verify
from .setup_merge_render import register_setup_merge_render
from .setup_consolidate import register_setup_consolidate
from .setup_starter import register_setup_starter
from .setup_proof import register_setup_proof
from .doc_changelog import register_doc_changelog
from .doc_mcp_verify import register_doc_mcp_verify
from .status_about import register_status_about
from .status_bullets_gather import register_status_bullets_gather
from .status_pr_verify import register_status_pr_verify
from .status_seat_span import register_status_seat_span
from .status_claims_check import register_status_claims_check
from .status_issue_route import register_status_issue_route
from .status_receipts_draft import register_status_receipts_draft
from .status_scripture_check import register_status_scripture_check
from .status_friction_scrape import register_status_friction_scrape
from .flow_about import register_flow_about
from .flow_implement import register_flow_implement
from .watch_about import register_watch_about
from .watch_reconcile_act import register_watch_land, register_watch_reconcile_act
from .watch_queue import register_watch_queue
from .sweep_about import register_sweep_about
from .sweep_read_back import register_sweep_read_back
from .prove import register_prove
from .slice_about import register_slice_about
from .slice_adjust import register_slice_adjust


def register(registry: Registry) -> None:
    register_setup_about(registry)
    register_setup_verify(registry)
    register_setup_merge_render(registry)
    register_setup_consolidate(registry)
    register_setup_starter(registry)
    register_setup_proof(registry)
    register_doc_changelog(registry)
    register_doc_mcp_verify(registry)
    register_status_about(registry)
    register_status_bullets_gather(registry)
    register_status_pr_verify(registry)
    register_status_seat_span(registry)
    register_status_claims_check(registry)
    register_status_issue_route(registry)
    register_status_receipts_draft(registry)
    register_status_scripture_check(registry)
    register_status_friction_scrape(registry)
    register_flow_about(registry)
    register_flow_implement(registry)
    register_watch_about(registry)
    register_watch_reconcile_act(registry)
    register_watch_land(registry)
    register_watch_queue(registry)
    register_sweep_about(registry)
    register_sweep_read_back(registry)
    register_prove(registry)
    register_slice_about(registry)
    register_slice_adjust(registry)
