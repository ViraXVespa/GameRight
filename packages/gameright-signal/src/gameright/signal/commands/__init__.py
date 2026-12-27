"""The signal group's command handlers.

Every handler is a thin front door: the library modules
(journal, router, reconciler, census, metrics, setup, publish) do
the work; these translate arguments in and a ``Found`` out, in the
house's command form — short lines, one machine-readable result.
"""
from __future__ import annotations
from .board import (
    board_reconcile_cmd,  # noqa: F401
    census_cmd,  # noqa: F401
)
from .checks import (
    figcheck_cmd,  # noqa: F401
    gh_access_cmd,  # noqa: F401
    merge_regen_cmd,  # noqa: F401
)
from .adopt import adopt_schema_cmd  # noqa: F401
from .populate import populate_cmd  # noqa: F401
from .publish import (
    adapter_cmd,  # noqa: F401
    emit_cmd,  # noqa: F401
    publish_cmd,  # noqa: F401
    tail_cmd,  # noqa: F401
    token_cmd,  # noqa: F401
)
from .queue import (
    queue_monitor_cmd,  # noqa: F401
    queue_resources_cmd,  # noqa: F401
    queue_run_cmd,  # noqa: F401
    queue_status_cmd,  # noqa: F401
    queue_submit_cmd,  # noqa: F401
    queue_wait_cmd,  # noqa: F401
)
from .relay import (
    _relay_dsn,  # noqa: F401
    assignment_record_cmd,  # noqa: F401
    relay_answer_cmd,  # noqa: F401
    relay_ask_cmd,  # noqa: F401
)
from .setup import (
    privacy_cmd,  # noqa: F401
    serve_cmd,  # noqa: F401
    setup_cmd,  # noqa: F401
)
from .staffing import staffing_cmd  # noqa: F401
from .workers import (
    gpu_account_cmd,  # noqa: F401
    handover_cmd,  # noqa: F401
    metrics_cmd,  # noqa: F401
    wake_script_cmd,  # noqa: F401
)
from .worktrees import worktrees_cmd  # noqa: F401
