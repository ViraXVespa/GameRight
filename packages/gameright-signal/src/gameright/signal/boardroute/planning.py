from __future__ import annotations
from dataclasses import dataclass, field
from ..router import ORCHESTRATOR
from ..typedstore import TypedStore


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
