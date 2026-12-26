from __future__ import annotations
from ..envelope import Event, make_event
from .vocabulary import AdapterConfig, iso_ts
from .comments import _record_comment_events


def _pr_poll_events(
    config: AdapterConfig, repo: str, old: dict | None, new: dict, observed_at: float
) -> list[Event]:
    events: list[Event] = []
    n = new["number"]
    # The verdict's facts ride the refs, as on the webhook
    # path (github_webhook._pr_refs): the journal persists
    # the envelope, never the source record, so the serve's
    # pr-verdict composition (GR #1698) reads exactly these.
    # The flat record carries no mergeable_state word and no
    # draft hold — the definite flag stands in their place.
    refs = {
        "pr": n,
        "head_sha": new.get("head_sha", ""),
        "state": new.get("state", ""),
        "merged": bool(new.get("merged")),
        "merged_at": iso_ts(new["merged_at"]) if new.get("merged_at") else "",
        "merge_commit_sha": "",
        "draft": False,
    }
    if isinstance(new.get("mergeable"), bool):
        refs["mergeable"] = new["mergeable"]
    updated = iso_ts(new.get("updated_at") or 0.0)
    if old is None:
        if new["state"] == "open":
            created = iso_ts(new.get("created_at") or 0.0)
            events.append(
                make_event(
                    "pr.opened",
                    occurred_at=new.get("created_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:opened@{created}",
                    source_record={"pull_request": new},
                    ingress="github-poll",
                    repo=repo,
                    refs=refs,
                    summary=f"{repo}#{n} PR opened: {new.get('title', '')}",
                )
            )
        return events
    old_sha = old.get("head_sha", "")
    new_sha = new.get("head_sha", "")
    if not old.get("merged") and new.get("merged"):
        merged_at = new.get("merged_at") or new.get("updated_at") or 0.0
        events.append(
            make_event(
                "pr.merged",
                occurred_at=merged_at,
                observed_at=observed_at,
                provenance="observed",
                source_key=f"github:{repo}:pr:{n}:merged@{iso_ts(merged_at)}",
                source_record={"pull_request": new},
                ingress="github-poll",
                repo=repo,
                refs=refs,
                summary=f"{repo}#{n} PR merged: {new.get('title', '')}",
            )
        )
    elif old["state"] == "open" and new["state"] == "closed":
        events.append(
            make_event(
                "pr.closed",
                occurred_at=new.get("updated_at") or 0.0,
                observed_at=observed_at,
                provenance="observed",
                source_key=f"github:{repo}:pr:{n}:closed@{updated}",
                source_record={"pull_request": new},
                ingress="github-poll",
                repo=repo,
                refs=refs,
                summary=f"{repo}#{n} PR closed unmerged: {new.get('title', '')}",
            )
        )
    elif new["state"] == "open" and old_sha != new_sha:
        events.append(
            make_event(
                "pr.updated",
                occurred_at=new.get("updated_at") or 0.0,
                observed_at=observed_at,
                provenance="observed",
                source_key=f"github:{repo}:pr:{n}:updated@{new_sha}",
                source_record={"pull_request": new},
                ingress="github-poll",
                repo=repo,
                refs=refs,
                summary=f"{repo}#{n} PR updated (head {new_sha[:7]})",
            )
        )
    if new["state"] == "open":
        was_mergeable = old.get("mergeable")
        is_mergeable = new.get("mergeable")
        if is_mergeable is False and was_mergeable is not False:
            checks_word = new.get("checks", "none")
            conflict_refs = {**refs, "checks_state": checks_word}
            if checks_word == "none":
                # Zero CI runs on the head: the count the record
                # states exactly (§5 #6).
                conflict_refs["checks"] = 0
                summary = f"{repo}#{n} PR conflicted with 0 CI runs — conflict, not a CI failure"
            else:
                summary = f"{repo}#{n} PR conflicted"
            events.append(
                make_event(
                    "pr.conflicted",
                    occurred_at=new.get("updated_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:conflicted@{new_sha}",
                    source_record={"pull_request": new},
                    ingress="github-poll",
                    repo=repo,
                    refs=conflict_refs,
                    summary=summary,
                )
            )
        elif was_mergeable is False and is_mergeable is not False and old_sha == new_sha:
            events.append(
                make_event(
                    "pr.updated",
                    occurred_at=new.get("updated_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:updated@{new_sha}",
                    source_record={"pull_request": new},
                    ingress="github-poll",
                    repo=repo,
                    refs=refs,
                    summary=f"{repo}#{n} PR conflict cleared",
                )
            )
        old_checks = old.get("checks", "none")
        new_checks = new.get("checks", "none")
        if new_checks != old_checks and new_checks in ("failure", "success"):
            word = "red" if new_checks == "failure" else "green"
            events.append(
                make_event(
                    f"ci.{word}",
                    occurred_at=new.get("updated_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:ci.{word}@{new_sha}",
                    source_record={"pull_request": new},
                    ingress="github-poll",
                    repo=repo,
                    refs={**refs, "checks_state": new_checks},
                    summary=f"{repo}#{n} CI {word} (rollup {new_checks} on {new_sha[:7]})",
                )
            )
    events.extend(
        _record_comment_events(config, repo, old, new, owner_number=n, on_pr=True, observed_at=observed_at)
    )
    return events
