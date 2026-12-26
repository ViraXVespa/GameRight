"""The Postgres journal store (GR #1091): the journal's flagship
store — the one the design stands on.

The store is a setup choice, named where the deployment
declares its journal (``deployment.json``'s ``journal`` entry, or
the ``--journal`` argument): a path names the SQLite store (or
the JSONL store); a ``postgres://`` DSN names this one.
**PostgreSQL stands as the flagship.** The SQLite and JSONL
stores are afterthought backends for small standalone
deployments, and nothing in this system is bounded by their
forms.

This backend's reason to exist is push. SQLite consumers poll
(the tailer, the pollers, the page's reads — unchanged under that
backend); a Postgres append NOTIFYs on the journal's channel, and
a consumer LISTENs (``subscribe``) instead of polling — the
SqlDependency shape in Postgres's native form, adopted rather
than emulated. The NOTIFY payload is stated here: a compact
JSON object naming the appended row — ``seq``, ``event_id``,
``type`` — so a woken consumer reads from the seq it holds.

Claim changes carry a channel of their own (GR #1729,
``claiming.CLAIMS_CHANNEL``): an append whose projection
changes claim standing NOTIFYs the movement — issue,
worker, action, seq — in the same transaction, and
``subscribe_claims`` is its LISTEN side. Claims are the
one standing state managed through SQL notifications in
this form because the Author's design names them so;
the derivation that effects them is the standing
projection's, identical on both backends — only the
push is this store's.

The contract is the journal interface, whole: append-only, the
chain hash over the previous row's chain and the event's canonical
envelope (the same ``_chain`` the other stores use, so a history
verifies identically under either backend), append idempotent on
the dedupe key. The #983 discipline carries over: dedupe check,
chain-head re-read and insert in one transaction, appends
serialized across processes by a transaction-scoped advisory
lock. The driver is psycopg 3, an optional dependency (the
package's ``postgres`` extra): this module imports without it,
and opening the store without it names the cure.

The store supervises its own connection (GR #1535). The main
connection is a process-lifetime object, and a server-side loss
— the database restarted, the backend terminated — left every
operation raising on a connection that would never answer
again while the process holding it stood live and its
restart-on-failure supervision saw nothing to restart: the
2026-12-20 specimen hung 47 minutes in exactly that shape. An
operation that meets a lost connection now hands it to a
recovery standing inside a stated bound
(``RECOVERY_BOUND_SECONDS``): re-establishment retries on a
bounded backoff until a fresh connection answers a probe, and
the operation retries on it. The bound exhausted, the store
latches the connection lost and refuses every operation with
the reason named — and a serve standing on the store reads
that state (``connection_fatal``) and ends, so the
deployment's supervision can do its one job. The state reads
(``_state_connection``) hold no standing connection — each
opens its own — and never needed the cure.
"""
from __future__ import annotations
from .journal import PostgresJournal  # noqa: F401
from .vocabulary import (
    APPEND_LOCK_KEY,  # noqa: F401
    AppendNotice,  # noqa: F401
    JournalConnectionLost,  # noqa: F401
    JournalOpenLockTimeout,  # noqa: F401
    NOTIFY_CHANNEL,  # noqa: F401
    OPEN_ATTEMPTS,  # noqa: F401
    OPEN_LOCK_TIMEOUT_SECONDS,  # noqa: F401
    OPEN_RETRY_PAUSE_SECONDS,  # noqa: F401
    RECOVERY_BACKOFF_CAP,  # noqa: F401
    RECOVERY_BACKOFF_START,  # noqa: F401
    RECOVERY_BOUND_SECONDS,  # noqa: F401
    RECOVERY_CONNECT_TIMEOUT,  # noqa: F401
    SCHEMA_FORM,  # noqa: F401
    _driver,  # noqa: F401
)
