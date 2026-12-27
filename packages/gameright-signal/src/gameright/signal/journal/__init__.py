"""The reference classifier (GR #2212).

The event journal's stores — SQLite, JSONL, and the journal's
own Postgres store — stand archived out of the live tree,
preserved on the archive branch ``archive/journal-stores-2037``
(GR #2037), and the journal read path that resolved through
them stands retired: no journal opens from this package, and
no command resolves through one. The system's one standing
store is the domain layer on PostgreSQL, read by the domain
commands. What stands here is the classifier the domain
surfaces read references with — ``journal_backend_for`` names
the store a reference names, and setup and the typed store
refuse a non-Postgres reference by its verdict.

Publish-endpoint authentication is the ``TokenStore`` in
``gameright.signal.tokens``: one bearer <redacted> per agent
(per ingress), stored only as a SHA-256 hash in a
deployment-private file, verified in constant time. A token
names its agent on every event it publishes — the envelope's
``ingress`` is the authenticated agent, never a string the
publisher merely claims.
"""
from __future__ import annotations
from .backend import journal_backend_for  # noqa: F401
