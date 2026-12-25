"""The PR watcher's commands (issue #616): registration
and the reconciler — two of the doors into
``watchverdict``'s pure core. The webhook service and the
payload-replay command live in ``watchserve``.

The state file is the watcher's one record: registrations
(who watches which PR, and where its event goes), the
facts folded in, and what already fired. It lives outside
any repo tree — ``--state`` names it, else
``$GAMERIGHT_WATCH_STATE``, else ``watch.json`` under the
user's state directory — because a registration is a fact
about the watching machine, not about a tree. The webhook
secret is never in it: the state file names destinations,
never credentials. Every handler here is thin by design —
read the state, call the core, write it back, print what
happened in plain words; the judging is the core's alone.
"""
from __future__ import annotations
import json
from .reconcile import reconcile  # noqa: F401
from .registrations import (
    _refusal,  # noqa: F401
    _repo_pr,  # noqa: F401
    register,  # noqa: F401
    registrations,  # noqa: F401
    unregister,  # noqa: F401
)
from .state import (
    STATE_ENV,  # noqa: F401
    append_events,  # noqa: F401
    default_state_path,  # noqa: F401
    load_state,  # noqa: F401
    save_state,  # noqa: F401
    state_path,  # noqa: F401
)
