"""The signal group's command handlers.

Every handler is a thin front door: the library modules
(router, reconciler, census, setup, publish) do
the work; these translate arguments in and a ``Found`` out, in the
house's command form — short lines, one machine-readable result.
"""
from __future__ import annotations
from .board import (
    board_reconcile_cmd,  # noqa: F401
    census_cmd,  # noqa: F401
)
from .checks import gh_access_cmd  # noqa: F401
from .adopt import adopt_schema_cmd  # noqa: F401
from .advance import advance_cmd  # noqa: F401
from .serverconfig import server_config_cmd  # noqa: F401
from .blocked import blocked_cmd  # noqa: F401
from .deliver import deliver_cmd  # noqa: F401
from .livestream import livestream_cmd  # noqa: F401
from .receive import receive_cmd  # noqa: F401
from .deskqueue import desk_queue_cmd  # noqa: F401
from .chain import chain_cmd  # noqa: F401
from .activity import activity_cmd  # noqa: F401
from .authoringress import author_land_cmd  # noqa: F401
from .lane import lane_cmd  # noqa: F401
from .verify import verify_cmd  # noqa: F401
from .populate import populate_cmd  # noqa: F401
from .publish import (
    adapter_cmd,  # noqa: F401
    emit_cmd,  # noqa: F401
    publish_cmd,  # noqa: F401
)
from .queue import (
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
from .read import signal_read_cmd  # noqa: F401
from .hostload import host_load_cmd  # noqa: F401
from .wiring import trigger_arm_cmd  # noqa: F401
from .wait import signal_wait_cmd  # noqa: F401
from .setup import (
    privacy_cmd,  # noqa: F401
    serve_cmd,  # noqa: F401
    setup_cmd,  # noqa: F401
)
from .worktrees import worktrees_cmd  # noqa: F401
from .grokbot import (
    grok_bot_setup_cmd,  # noqa: F401
    grok_bot_webhook_cmd,  # noqa: F401
    observe_cmd,  # noqa: F401
)
from .surface import (
    surface_cmd,  # noqa: F401
    surface_setup_cmd,  # noqa: F401
)
from .suite import suite_cmd  # noqa: F401
