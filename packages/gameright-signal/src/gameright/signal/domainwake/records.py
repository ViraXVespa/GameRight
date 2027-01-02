from __future__ import annotations
import json


#: The wake channel: the occasioning writes fire it
#: in their own transactions, and the listener stands
#: on it — the chain's one channel for this surface,
#: beside the state channel and the claims channel.
WAKE_CHANNEL = "gameright_wake"


#: The classes, as the schema's CHECK names them.
KIND_BLOCKER_CARD = "blocker-card"


KIND_OUTSIDE_PR = "outside-pr"


KIND_WORKER_STOPPED = "worker-stopped"


KIND_SEAT_UNREFILLED = "seat-unrefilled"


KIND_GROUPING_DISCHARGED = "grouping-discharged"


KIND_STANDING_CONDITION = "standing-condition"


#: A divergence opening in an area (or at a stated
#: job's step grain), routed to its desk for triage
#: (GR #3146): the divergence derivation's newly
#: standing instance is its occasion — a derivation
#: read on a firing that already travels, never a
#: write of the derivation's own. The row names its
#: subject by the area key at area grain and carries
#: the worker at step grain; an area-grain row
#: carries no object reference, its desk derived
#: through the routes join and named in its refs.
KIND_DIVERGENCE = "divergence"


#: A comment landing by the deployment's declared
#: principal (GR #2138): the one comment class the
#: design carries as first-class — the journal
#: design's §5 #19 named it beside ``comment.created``
#: itself — landing in this layer as an occasion row,
#: never as state: the layer holds no comments table,
#: and the row derives no routing. Written by the
#: GitHub ingress (``domainwrite``).
KIND_PRINCIPAL_COMMENT = "principal-comment"


#: A claim judgment refused (GR #2138): a take
#: against another's live hold, a release by a
#: non-holder, a take naming no holder — the
#: attempt standing in the record as the attempt it
#: was (GR #1729's form, whose journal append this
#: layer does not keep), where a successful movement
#: leaves only the claim columns and its claims-
#: channel notice. Written by the GitHub ingress
#: (``domainwrite``).
KIND_CLAIM_REFUSED = "claim-refused"


KINDS = (
    KIND_BLOCKER_CARD,
    KIND_OUTSIDE_PR,
    KIND_WORKER_STOPPED,
    KIND_SEAT_UNREFILLED,
    KIND_GROUPING_DISCHARGED,
    KIND_STANDING_CONDITION,
    KIND_DIVERGENCE,
    KIND_PRINCIPAL_COMMENT,
    KIND_CLAIM_REFUSED,
)


#: The dispositions a row can end in.
DISPOSITIONS = ("acted", "no-act")


#: The Priority field, and the values of it that
#: announce a blocker card (GR #3187): the field's
#: standing at high or critical is the crossing the
#: blocker-card derivation judges — the label form's
#: pair (priority:high, priority:critical) carried
#: over whole onto the field's own vocabulary, the
#: standing read from the issue's field record
#: (issue_field_values), never from its labels. The
#: refill's PRIORITY_VALUES in domainconsume names
#: the pair for its draw.
PRIORITY_FIELD = "Priority"
PRIORITY_VALUES = ("high", "critical")


#: The outside surfaces of record, as branch
#: namespaces (GR #2184): the surfaces that have
#: stood outside the house's seats while working
#: under the house's shared account login — the
#: Grok CLI session's ``grok/`` (GR #1855's
#: standing instance) and the restoration's
#: ``bot/``. The outside-pr judgment reads the
#: author as a fact beside the branch: a foreign
#: login is outside whatever its branch says, and
#: these namespaces are how the delivery states an
#: outside surface working under the shared login.
#: A surface with its own login needs no namespace
#: here — the author fact carries it.
OUTSIDE_BRANCH_NAMESPACES = ("grok/", "bot/")


class WakeRefusal(ValueError):
    """A wake act that cannot stand, in plain words:
    a disposition over a row that stands disposed
    already, a no-act carrying no reason, a row the
    table does not hold. The act names what it cannot
    do rather than half-doing it."""


def wake_payload(wake_id: int, key: str) -> str:
    """The wake channel's NOTIFY payload: the domain
    layer's key form — the table, the row's id, and
    the row's natural name. A key, never the record:
    a woken listener re-reads the row."""
    from ..domainwrite import domain_payload

    return domain_payload("wake_entries", wake_id, key)


def record_wake(db, kind: str, subject: str, *,
                issue_id: int | None = None,
                pull_request_id: int | None = None,
                worker_id: int | None = None,
                relay_id: int | None = None,
                refs: dict | None = None) -> int:
    """One wake row, written inside the caller's
    transaction — the occasioning write's own act, so
    the row and the write that occasioned it stand or
    fall together. Commits nothing and fires nothing
    itself: the caller fires :func:`wake_payload` on
    :data:`WAKE_CHANNEL` through its own notice
    discipline, inside the same transaction, so the
    wake is delivered at the commit that lands the
    row — never before it, and never for a write that
    rolled back. Returns the row's id."""
    row = db.execute(
        "INSERT INTO wake_entries"
        " (kind, subject, issue_id, pull_request_id,"
        " worker_id, relay_id, refs)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
        (str(kind), str(subject),
         issue_id, pull_request_id, worker_id, relay_id,
         json.dumps(refs or {}, sort_keys=True)),
    ).fetchone()
    return int(row[0])
