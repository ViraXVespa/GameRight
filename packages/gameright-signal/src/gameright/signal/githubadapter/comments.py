from __future__ import annotations
from dataclasses import dataclass, field
from ..conventions import parse_claim
from ..envelope import Event, make_event
from .vocabulary import AdapterConfig, CLAIM_VIA_COMMENT


def _comment_events(
    config: AdapterConfig,
    *,
    repo: str,
    comment_id: str,
    author: str,
    body: str,
    created_at: float,
    url: str,
    owner_number: int,
    on_pr: bool,
    observed_at: float,
    ingress: str,
    source_record: dict,
) -> list[Event]:
    """The events one comment carries: the comment itself, the
    principal's first-class event when the author is the
    deployment's declared principal (§5 #19), and a claim event
    when the comment is one and this board reads claims from
    comments (§4.0)."""
    events: list[Event] = []
    refs = {"comment": comment_id, "url": url}
    refs["pr" if on_pr else "issue"] = owner_number
    refs["author"] = author
    key = f"github:comment:{comment_id}"
    events.append(
        make_event(
            "comment.created",
            occurred_at=created_at,
            observed_at=observed_at,
            provenance="observed",
            source_key=key,
            source_record=source_record,
            ingress=ingress,
            repo=repo,
            refs=refs,
            summary=f"{repo}#{owner_number}: comment by {author}",
        )
    )
    if config.principal_login and author == config.principal_login:
        events.append(
            make_event(
                "principal.commented",
                occurred_at=created_at,
                observed_at=observed_at,
                provenance="observed",
                source_key=key,
                source_record=source_record,
                ingress=ingress,
                repo=repo,
                refs=refs,
                summary=f"{repo}#{owner_number}: principal commented",
            )
        )
    if config.claim_via(repo) == CLAIM_VIA_COMMENT:
        stripped = (body or "").lstrip()
        claimed = False
        for marker, event_type in (("/claim", "claim.taken"), ("/release", "claim.released")):
            if stripped.startswith(marker):
                events.append(
                    make_event(
                        event_type,
                        occurred_at=created_at,
                        observed_at=observed_at,
                        provenance="observed",
                        source_key=f"{key}:{event_type}",
                        source_record=source_record,
                        ingress=ingress,
                        repo=repo,
                        refs=refs,
                        summary=f"{repo}#{owner_number}: claim "
                        f"{'taken' if event_type == 'claim.taken' else 'released'} (comment)",
                    )
                )
                claimed = True
                break
        if not claimed and parse_claim(body or "") is not None:
            # The §4.1 claim record is the shipped convention (the
            # spine's conventions/): on a comment board, a comment
            # carrying a claim record IS a claim — the /claim marker
            # is the board's shorthand, not the only form. Keyed as
            # the marker form keys it, so a comment that somehow
            # carries both derives the claim once. (The bridge the
            # spine's interim deriver carried; kept at this
            # module's landing and named on #952.)
            events.append(
                make_event(
                    "claim.taken",
                    occurred_at=created_at,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"{key}:claim.taken",
                    source_record=source_record,
                    ingress=ingress,
                    repo=repo,
                    refs=refs,
                    summary=f"{repo}#{owner_number}: claim taken (claim record)",
                )
            )
    return events


@dataclass
class PollState:
    """Diffing scaffolding: per-repo last-seen snapshots, as
    record_dicts. Not a state store — it records what the poller
    last saw so it can name what changed, and nothing else."""

    baselined: bool = False
    issues: dict = field(default_factory=dict)  # repo -> {number: record_dict}
    prs: dict = field(default_factory=dict)  # repo -> {number: record_dict}

    def to_dict(self) -> dict:
        return {
            "baselined": self.baselined,
            "issues": self.issues,
            "prs": self.prs,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PollState":
        return cls(
            baselined=bool(data.get("baselined", False)),
            issues=data.get("issues", {}),
            prs=data.get("prs", {}),
        )


def _record_comment_events(
    config: AdapterConfig,
    repo: str,
    old: dict | None,
    new: dict,
    *,
    owner_number: int,
    on_pr: bool,
    observed_at: float,
) -> list[Event]:
    """Comment events for comments present in the new snapshot
    but not the old — the poll path's comment derivation, over
    CommentRecords carried inside the issue/PR record."""
    events: list[Event] = []
    old_ids = {c["id"] for c in (old or {}).get("comments", [])}
    for comment in new.get("comments", []):
        if comment["id"] in old_ids:
            continue
        events.extend(
            _comment_events(
                config,
                repo=repo,
                comment_id=str(comment["id"]),
                author=comment.get("author", ""),
                body=comment.get("body") or "",
                created_at=float(comment.get("created_at") or 0.0),
                url="",
                owner_number=owner_number,
                on_pr=on_pr,
                observed_at=observed_at,
                ingress="github-poll",
                source_record={"comment": comment},
            )
        )
    return events
