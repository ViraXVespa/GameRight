"""The board-event router's recipient derivation, in the
store form (GR #1598; the derivation the typed store's
component registry names for the board-router — "board
events matched to desks and holders, as a query over the
claims table", GR #1565 — the table's name in the
registry's seed; since GR #1729 the query stands over
the journal's claim derivation, and the seed's words are
history's).

The router as landed (GR #1172) carries this derivation in
the deployment's consumer: a fold over the journal's worker
lifecycle for its open set, a live board read for its claims
fallback, and signal lines appended to the inbox of record.
The derivation's rule — who a board event is delivered to —
is the chain's, not the deployment's, and in the re-derived
form it stands here, over the typed store: the holder join
is a query over the claim derivation (`TypedStore.holders`
— "the router's question, answered by the store"), and a
delivery is a row (`deliveries.deliver`), read back from
the store.

**The default (GR #1598).** A board event on an issue no
worker holds is delivered to the owning desk — the desk
holds its pool's unclaimed work, so a comment, a label
move, or a prerequisite landing on any open issue
reaches a chair that can act on it. A defaulted
delivery reads as defaulted in its own refs: `routed`
stands `no-holder` and the join stands `no-holder-fallback`
(the standing marks, carried from the inbox form into the
row), where a held delivery names its holder and its join
instead. The two are never indistinguishable.

**No empty recipient.** The filing's second clause: the
delivered record names its recipient in every case, and an
empty recipient reads as a defect in the pass, not a
delivery. The derivation enforces it at its own boundary —
every planned delivery's desk is checked as the plan
stands, and a derivation that yields an empty desk (a
desk map naming a repo to an empty string) refuses by
name, `BoardRouteRefused`, and writes no row. There is
no plan this module returns whose delivery resolves to
nobody.

**The classes carried** are the routing table's, as the
landed router states them: a comment on an issue
(`board.comment`), a state-changing label move
(`board.state`), a prerequisite landing reaching each
dependent the closing frees (`board.prerequisite`), and
the PR rows (`board.pr`) — a PR event to the owning desk,
a merge to the holders of its linked issues and to the
orchestrator, or to the owning desk by the same default
when no linked issue is held. A comment that is itself a
claim or release record is the holder join's own traffic
and plans nothing; `principal.commented` is its
`comment.created` twin and plans nothing. An event
matching no row plans nothing and is counted, not
delivered — journaled-only by design.

**Named, not carried.** Two clauses of the table as filed
await an ingress that journals them, and no derivation can
route what the journal does not carry: a priority raise
derives no journal event (priority labels stand outside
the label derivation's gate set), and a blocked-by link
added or removed derives none either. The day an ingress
journals them, this derivation's rows consume them — a
priority move is a `gate.changed` shape away. The landing
wake (GR #1503) likewise stands outside this derivation:
its address is the predecessor's own staging record, read
at the merge, and its addressed-to-no-one count is the
design's own accounting (GR #1612 carries its specimens);
this module's default governs the rows that address a
holder or a desk, and does not re-address the wake.

Dedupe is the store's read: a re-route of the same source
event finds its row already standing undelivered — keyed
on the refs the row carries (kind, desk, source key, and
the issue or PR it names) — and writes no second row.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .deliveries import deliver
from .router import ORCHESTRATOR
from .typedstore import TypedStore

#: The PR event types the routing table carries to the
#: owning desk (the landed router's set, unchanged).
PR_EVENT_TYPES = ("pr.opened", "pr.updated", "pr.conflicted", "pr.closed")


class BoardRouteRefused(Exception):
    """A recipient derivation yielded an empty desk: the
    event is named, the join that produced it is named,
    and no delivery is written. An empty recipient is a
    defect in the pass, never a delivery (GR #1598)."""


@dataclass
class PlannedDelivery:
    """One delivery the derivation plans: the desk it
    addresses, the row's kind, its summary, and its refs —
    the join rides the refs, as the inbox form carried it,
    so the row reads back with its derivation standing."""

    desk: str
    kind: str
    summary: str
    refs: dict = field(default_factory=dict)

    @property
    def join(self) -> str:
        return str(self.refs.get("join") or "")


def owning_desk(repo: str, desk_map: dict[str, str]) -> str:
    """The desk that owns a repo, from the deployment's
    desk map (data, keyed by the repo's short name); a repo
    the map does not name stands with the orchestrator —
    the landed router's named fallback, never a silent
    drop."""
    return desk_map.get(repo.rsplit("/", 1)[-1], ORCHESTRATOR)


def issue_ref_of(repo: str, number) -> str:
    return f"{repo.rsplit('/', 1)[-1]}#{number}"


def holder_deliveries(store: TypedStore, repo: str, number,
                      kind: str, summary: str, base_refs: dict,
                      extra_refs: dict,
                      desk_map: dict[str, str]) -> tuple[list[PlannedDelivery], str]:
    """The holder join for an issue event, as queries over
    the store: the claim derivation's standing holds first —
    one delivery per holding agent, addressed to the
    owning desk, naming its agent — and the owning desk by
    the default where no hold stands. Returns the planned
    deliveries and the join that produced them."""
    desk = owning_desk(repo, desk_map)
    if number is None:
        return ([PlannedDelivery(
            desk=desk, kind=kind, summary=summary,
            refs={**base_refs, **extra_refs})], "no-ref-fallback")
    base = {**base_refs, "issue_ref": issue_ref_of(repo, number)}
    holders = store.holders(repo, int(number))
    if holders:
        return ([PlannedDelivery(
                    desk=desk, kind=kind, summary=summary,
                    refs={**base, **extra_refs, "agent": agent})
                 for agent in holders], "claims-derivation")
    return ([PlannedDelivery(
        desk=desk, kind=kind, summary=summary,
        refs={**base, **extra_refs, "routed": "no-holder"})],
        "no-holder-fallback")


def _ref_number(ref: str) -> int | None:
    tail = ref.rsplit("#", 1)[-1]
    return int(tail) if tail.isdigit() else None


def plan_deliveries(store: TypedStore, event: dict, *,
                    desk_map: dict[str, str],
                    claim_comment_keys=frozenset(),
                    dependents=None,
                    pr_refs=None) -> tuple[list[PlannedDelivery], str]:
    """One journal event (in the journal's serialized
    shape) against the routing table. Returns the planned
    deliveries and the disposition — a row's name, or
    `deduped` / `claim-form` / `no-row` for an event that
    plans nothing. The live reads the landed router stubs
    at its context's joints ride here the same way:
    `dependents(repo, number)` names the issues a closing
    frees, `pr_refs(repo, number)` a PR's linked issue
    refs; the holder join itself is the store's query, not
    a joint. Every planned delivery's desk is validated
    before the plan returns — an empty desk refuses."""
    kind = event.get("type") or ""
    refs = event.get("refs") or {}
    repo = event.get("repo") or ""
    summary = event.get("summary") or ""
    base = {"event_id": event.get("event_id", ""),
            "source_key": event.get("source_key", ""),
            "url": refs.get("url", "")}
    planned: list[PlannedDelivery] = []
    disposition = "no-row"

    if kind == "principal.commented":
        # The same source movement as its comment.created —
        # one source key, one delivery (the envelope's dedupe).
        return [], "deduped"

    if kind == "comment.created" and "issue" in refs:
        if event.get("source_key") in claim_comment_keys:
            return [], "claim-form"
        planned, join = holder_deliveries(
            store, repo, refs.get("issue"), "board.comment", summary,
            base, {"author": refs.get("author", "")}, desk_map)
        disposition = "row:comment"
    elif kind == "gate.changed":
        planned, join = holder_deliveries(
            store, repo, refs.get("issue"), "board.state", summary,
            base, {"label": refs.get("label", ""),
                   "change": refs.get("change", "")}, desk_map)
        disposition = "row:label"
    elif kind == "issue.closed":
        number = refs.get("issue")
        if number is None:
            return [], "no-row"
        for dep in (dependents(repo, int(number)) if dependents else []):
            found, dep_join = holder_deliveries(
                store, repo, dep, "board.prerequisite",
                f"{repo}#{dep}: its wait on {repo}#{number} ended — "
                f"the prerequisite closed",
                base, {"prerequisite": issue_ref_of(repo, number)},
                desk_map)
            for delivery in found:
                delivery.refs["join"] = dep_join
            planned.extend(found)
        disposition = "row:prerequisite"
    elif kind in PR_EVENT_TYPES or (kind == "comment.created" and "pr" in refs):
        planned = [PlannedDelivery(
            desk=owning_desk(repo, desk_map), kind="board.pr",
            summary=summary,
            refs={"event_id": base["event_id"],
                  "source_key": base["source_key"],
                  "pr": refs.get("pr", ""), "url": base["url"],
                  "join": "owning-desk"})]
        disposition = "row:pr"
    elif kind == "pr.merged":
        desk = owning_desk(repo, desk_map)
        pr_base = {"event_id": base["event_id"],
                   "source_key": base["source_key"],
                   "pr": refs.get("pr", ""), "url": base["url"]}
        held = False
        for ref in (pr_refs(repo, int(refs.get("pr") or 0)) if pr_refs else []):
            number = _ref_number(ref)
            if number is None:
                continue
            for agent in store.holders(repo, number):
                held = True
                planned.append(PlannedDelivery(
                    desk=desk, kind="board.pr", summary=summary,
                    refs={**pr_base, "issue_ref": ref, "agent": agent,
                          "join": "claims-derivation"}))
        if held:
            planned.append(PlannedDelivery(
                desk=ORCHESTRATOR, kind="board.pr", summary=summary,
                refs={**pr_base, "join": "type-case"}))
        else:
            planned.append(PlannedDelivery(
                desk=desk, kind="board.pr", summary=summary,
                refs={**pr_base, "routed": "no-holder",
                      "join": "no-holder-fallback"}))
        disposition = "row:pr"

    if disposition in ("row:comment", "row:label"):
        for delivery in planned:
            delivery.refs["join"] = join
    for delivery in planned:
        if not str(delivery.desk or "").strip():
            raise BoardRouteRefused(
                f"the recipient derivation for {kind} on "
                f"{delivery.refs.get('issue_ref') or repo} yielded an "
                f"empty desk (join: {delivery.join or 'unnamed'}) — "
                f"an empty recipient is a defect in the pass, not a "
                f"delivery; no row is written")
    return planned, disposition


def _row_key(delivery: PlannedDelivery) -> tuple:
    refs = delivery.refs
    return (delivery.kind, delivery.desk, refs.get("source_key", ""),
            refs.get("issue_ref", ""), refs.get("pr", ""))


def route_board_event(store: TypedStore, event: dict, *,
                      desk_map: dict[str, str], at: float,
                      claim_comment_keys=frozenset(),
                      dependents=None,
                      pr_refs=None) -> tuple[list[int], str]:
    """Plan one board event's deliveries and write them as
    rows in the typed store. Returns the written rows' ids
    and the plan's disposition. A delivery whose row
    already stands undelivered — the same kind, desk,
    source key, and issue or PR — is the same delivery
    fact and writes no second row."""
    planned, disposition = plan_deliveries(
        store, event, desk_map=desk_map,
        claim_comment_keys=claim_comment_keys,
        dependents=dependents, pr_refs=pr_refs)
    written: list[int] = []
    standing: dict[str, list[dict]] = {}
    for delivery in planned:
        if delivery.desk not in standing:
            standing[delivery.desk] = store.undelivered(delivery.desk)
        key = _row_key(delivery)
        if any(_row_key(PlannedDelivery(
                desk=row["desk"], kind=row["kind"], summary=row["summary"],
                refs=row["refs"])) == key
               for row in standing[delivery.desk]):
            continue
        row_id = deliver(store, desk=delivery.desk, kind=delivery.kind,
                         summary=delivery.summary, refs=delivery.refs, at=at)
        written.append(row_id)
        standing[delivery.desk].append(
            {"desk": delivery.desk, "kind": delivery.kind,
             "summary": delivery.summary, "refs": delivery.refs})
    return written, disposition
