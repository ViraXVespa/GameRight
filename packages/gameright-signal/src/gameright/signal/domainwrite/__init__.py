"""The write side (GR #1765): the three ingress points
write the domain tables.

The settled SQL design (GR #1760, locked by the Author's
word) holds current state as the record in typed domain
tables (``domainschema``, GR #1764). This module is how
state gets there: the design's three ingress points —
GitHub, the per-surface monitors, the Resource Monitor —
writing the domain tables as ordinary INSERTs and
UPDATEs, each signal in its own transaction. The
journal's write machinery has no successor here: no
append, no dedupe probe, no advisory lock. Idempotency
is the natural key of the thing recorded — an issue is
its (repository, number), a check fact is its (pull
request, name), a worker's Job is its (worker, issue,
started moment) — so a redelivered signal updates or
no-ops instead of double-recording, by the schema's own
constraints.

**NOTIFY at commit.** A write that changes a row fires
its notice inside its transaction — delivered at
commit, never before — through the schema's one
recording function (``record_notice``, GR #3027),
which lands the notice in the notices record in the
same transaction, so the record holds exactly the
delivered notices. The firing stands on the design's channels: one
channel for state changes (:data:`DOMAIN_CHANNEL`), the
claims movement carried on the claims channel
(``CLAIMS_CHANNEL``) — the design's two channels. The payload is a key, never the record:
a compact JSON object naming the table, the row, and
the row's natural name — a woken consumer re-reads
current state, exactly as the design states the notice's
terms. A write that changes nothing fires nothing: the
notice is for a change, not for a signal that arrived.
The wake surface's writes (GR #1855, ``domainwake``)
ride the same discipline on their own channel: this
side's occasioning writes — a blocker-class card's
entry, an outside opening, a death, a flag stop — land
their wake rows in the write's own transaction and fire
the wake notice with them.
"""
from __future__ import annotations
from .documents import (
    DESIGN_DOCUMENTS,  # noqa: F401
    design_paths_changed,  # noqa: F401
    ensure_pull_request,  # noqa: F401
    issue_id_for,  # noqa: F401
    remove_repo_document,  # noqa: F401
    upsert_repo_document,  # noqa: F401
)
from .payload import (
    CLAIMS_CHANNEL,  # noqa: F401
    DOMAIN_CHANNEL,  # noqa: F401
    RECONCILED_ACTION,  # noqa: F401
    RESOURCE_QUEUES,  # noqa: F401
    claim_payload,  # noqa: F401
    domain_payload,  # noqa: F401
)
from .upsert import (
    ensure_repository,  # noqa: F401
    ensure_worker,  # noqa: F401
    repository_for_ref,  # noqa: F401
    resolve_repository,  # noqa: F401
    upsert_issue,  # noqa: F401
    upsert_pull_request,  # noqa: F401
)
from .writer import DomainWriter  # noqa: F401

__all__ = [
    "DESIGN_DOCUMENTS",
    "DOMAIN_CHANNEL",
    "RECONCILED_ACTION",
    "RESOURCE_QUEUES",
    "DomainWriter",
    "claim_payload",
    "design_paths_changed",
    "domain_payload",
    "ensure_pull_request",
    "ensure_repository",
    "repository_for_ref",
    "resolve_repository",
    "ensure_worker",
    "issue_id_for",
    "remove_repo_document",
    "upsert_issue",
    "upsert_pull_request",
    "upsert_repo_document",
]
