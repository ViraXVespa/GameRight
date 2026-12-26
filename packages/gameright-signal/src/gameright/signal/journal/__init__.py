"""The journal dispatch (GR #2037): the reference's shape,
and the refusal.

The event journal's stores — SQLite, JSONL, and the journal's
own Postgres store — stand archived out of the live tree,
preserved on the archive branch ``archive/journal-stores-2037``.
The system's one standing store is the domain layer on
PostgreSQL. What stands here is the dispatch the consumers
were written against, in its re-formed shape:
``journal_backend_for`` names the store a reference names,
and ``open_journal`` refuses every open in contract form,
naming the archived state and the domain layer's road.

Publish-endpoint authentication is the ``TokenStore`` in
``gameright.signal.tokens``: one bearer <redacted> per agent
(per ingress), stored only as a SHA-256 hash in a
deployment-private file, verified in constant time. A token
names its agent on every event it publishes — the envelope's
``ingress`` is the authenticated agent, never a string the
publisher merely claims.
"""
from __future__ import annotations
from .backend import (
    journal_backend_for,  # noqa: F401
    open_journal,  # noqa: F401
)
