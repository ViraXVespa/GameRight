from __future__ import annotations
from ..envelope import Event, make_event
from .vocabulary import AdapterConfig, CLAIM_LABEL, CLAIM_VIA_LABEL, iso_ts
from .comments import _record_comment_events


def _issue_poll_events(
    config: AdapterConfig, repo: str, old: dict | None, new: dict, observed_at: float
) -> list[Event]:
    events: list[Event] = []
    n = new["number"]
    refs = {"issue": n}
    updated = iso_ts(new.get("updated_at") or 0.0)
    if old is None:
        if new["state"] == "open":
            created = iso_ts(new.get("created_at") or 0.0)
            events.append(
                make_event(
                    "issue.opened",
                    occurred_at=new.get("created_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:issue.opened@{created}",
                    source_record={"issue": new},
                    ingress="github-poll",
                    repo=repo,
                    refs=refs,
                    summary=f"{repo}#{n} opened: {new.get('title', '')}",
                )
            )
        return events
    if old["state"] != new["state"]:
        if new["state"] == "closed":
            verb = "issue.closed"
            stamp = iso_ts(new.get("closed_at") or new.get("updated_at") or 0.0)
            occurred = new.get("closed_at") or new.get("updated_at") or 0.0
        else:
            verb = "issue.reopened"
            stamp = updated
            occurred = new.get("updated_at") or 0.0
        events.append(
            make_event(
                verb,
                occurred_at=occurred,
                observed_at=observed_at,
                provenance="observed",
                source_key=f"github:{repo}:issue:{n}:{verb}@{stamp}",
                source_record={"issue": new},
                ingress="github-poll",
                repo=repo,
                refs=refs,
                summary=f"{repo}#{n} {verb.split('.')[1]}: {new.get('title', '')}",
            )
        )
    old_labels = set(old.get("labels", []))
    new_labels = set(new.get("labels", []))
    if config.claim_via(repo) == CLAIM_VIA_LABEL:
        if CLAIM_LABEL in new_labels - old_labels:
            events.append(
                make_event(
                    "claim.taken",
                    occurred_at=new.get("updated_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:claim.taken@{updated}",
                    source_record={"issue": new},
                    ingress="github-poll",
                    repo=repo,
                    refs=refs,
                    summary=f"{repo}#{n}: claim taken",
                )
            )
        if CLAIM_LABEL in old_labels - new_labels:
            events.append(
                make_event(
                    "claim.released",
                    occurred_at=new.get("updated_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:claim.released@{updated}",
                    source_record={"issue": new},
                    ingress="github-poll",
                    repo=repo,
                    refs=refs,
                    summary=f"{repo}#{n}: claim released",
                )
            )
    for label in sorted((new_labels - old_labels) | (old_labels - new_labels)):
        if label in config.gate_labels:
            change = "added" if label in new_labels else "removed"
            events.append(
                make_event(
                    "gate.changed",
                    occurred_at=new.get("updated_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:gate:{label}:{change}@{updated}",
                    source_record={"issue": new},
                    ingress="github-poll",
                    repo=repo,
                    refs={**refs, "label": label, "change": change},
                    summary=f"{repo}#{n}: gate label {label} {change}",
                )
            )
    events.extend(
        _record_comment_events(config, repo, old, new, owner_number=n, on_pr=False, observed_at=observed_at)
    )
    return events
