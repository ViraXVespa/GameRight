"""The event journal (plan §3.6): append-only storage for events.

The journal is **not** a state store. It records that things
happened, never what is true now; if it were deleted tomorrow the
house loses signal history and nothing else — truth lives in the
systems of record. That asymmetry is deliberate, and the API keeps
it: a journal offers ``append``, ``read``, ``tail``, ``count``,
``verify`` and ``health`` — no update, no delete, at any layer.

Every row carries a chain hash over the previous row's chain and
its own canonical envelope, so a shortened, reordered or edited
history fails ``verify`` instead of passing quietly. Three stores
implement the interface: SQLite and JSONL — the §13 item 1 pair,
settled by measuring both, the measurement and the decision
recorded in this package's README — and Postgres (GR #1091),
the flagship store: the one the design stands on, whose
appends NOTIFY so consumers LISTEN instead of polling.
SQLite and JSONL stand as afterthought backends for small
standalone deployments, their bounds named where they bind;
nothing in the system is designed down to those bounds.
The router and the publish endpoint program against the
interface, never against a store.

Publish-endpoint authentication (§13 item 1, second half) is the
``TokenStore`` below: one bearer token per agent (per ingress),
stored only as a SHA-256 hash in a deployment-private file, verified
in constant time. A token names its agent on every event it
publishes — the envelope's ``ingress`` is the authenticated agent,
never a string the publisher merely claims.
"""
from __future__ import annotations
import sqlite3
from .backend import (
    journal_backend_for,  # noqa: F401
    open_journal,  # noqa: F401
)
from .results import (
    AppendResult,  # noqa: F401
    ChainFrontier,  # noqa: F401
    GENESIS,  # noqa: F401
    HEALTH_ADVANCE_BUDGET,  # noqa: F401
    HealthResult,  # noqa: F401
    PUMP_ADVANCE_CHUNK,  # noqa: F401
    ReadResult,  # noqa: F401
    VerifyResult,  # noqa: F401
    _chain,  # noqa: F401
    fcntl,  # noqa: F401
)
from .sqlite import SqliteJournal  # noqa: F401
