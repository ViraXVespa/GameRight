"""The GitHub adapter's webhook intake (plan §3.1): one
delivery mapped to envelope events, with the same source
identities the polling deriver produces, so a movement both
paths see is one event to the router. The subscribed set
includes ``issue_comment`` and pull-request review comments,
not only state changes.

Split from githubadapter.py at the file cap: webhook intake,
poll differ, and live source are the module's three named
joints. The comment derivation both paths share stays in
githubadapter.py, where the poll path also consumes it.
"""

from __future__ import annotations

from .envelope import Event, make_event
from .githubadapter import (
    CLAIM_LABEL,
    CLAIM_VIA_LABEL,
    AdapterConfig,
    _comment_events,
    parse_ts,
)


# ----------------------------------------------------------------


def _issue_refs(issue: dict) -> dict:
    return {"issue": issue["number"], "url": issue.get("html_url", "")}


def _pr_refs(pr: dict) -> dict:
    return {"pr": pr["number"], "url": pr.get("html_url", "")}


def events_from_webhook(
    config: AdapterConfig,
    event_name: str,
    payload: dict,
    *,
    observed_at: float,
) -> list[Event]:
    """Derive envelope events from one webhook delivery.

    ``event_name`` is the X-GitHub-Event value; ``payload`` the
    parsed JSON body. Deliveries outside the subscribed set derive
    nothing.
    """
    repo = (payload.get("repository") or {}).get("full_name", "")
    action = payload.get("action", "")
    ingress = "github-webhook"
    events: list[Event] = []

    if event_name == "issues":
        issue = payload["issue"]
        n = issue["number"]
        verb = {"opened": "issue.opened", "closed": "issue.closed", "reopened": "issue.reopened"}.get(action)
        if verb:
            # The stamp is the transition's own time, so the poll
            # path — which reads the same transition off the record
            # — derives the identical key.
            if action == "opened":
                stamp = issue.get("created_at", "")
            elif action == "closed":
                stamp = issue.get("closed_at") or issue.get("updated_at", "")
            else:
                stamp = issue.get("updated_at", "")
            events.append(
                make_event(
                    verb,
                    occurred_at=parse_ts(stamp),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:{verb}@{stamp}",
                    source_record={"issue": issue},
                    ingress=ingress,
                    repo=repo,
                    refs=_issue_refs(issue),
                    summary=f"{repo}#{n} {verb.split('.')[1]}: {issue.get('title', '')}",
                )
            )
        elif action in ("labeled", "unlabeled"):
            label = (payload.get("label") or {}).get("name", "")
            taken = action == "labeled"
            updated = issue.get("updated_at", "")
            if label == CLAIM_LABEL and config.claim_via(repo) == CLAIM_VIA_LABEL:
                events.append(
                    make_event(
                        "claim.taken" if taken else "claim.released",
                        occurred_at=parse_ts(updated),
                        observed_at=observed_at,
                        provenance="observed",
                        source_key=f"github:{repo}:issue:{n}:{'claim.taken' if taken else 'claim.released'}@{updated}",
                        source_record={"issue": issue},
                        ingress=ingress,
                        repo=repo,
                        refs=_issue_refs(issue),
                        summary=f"{repo}#{n}: claim {'taken' if taken else 'released'}",
                    )
                )
            elif label in config.gate_labels:
                events.append(
                    make_event(
                        "gate.changed",
                        occurred_at=parse_ts(updated),
                        observed_at=observed_at,
                        provenance="observed",
                        source_key=f"github:{repo}:issue:{n}:gate:{label}:{'added' if taken else 'removed'}@{updated}",
                        source_record={"issue": issue},
                        ingress=ingress,
                        repo=repo,
                        refs={**_issue_refs(issue), "label": label, "change": "added" if taken else "removed"},
                        summary=f"{repo}#{n}: gate label {label} {'added' if taken else 'removed'}",
                    )
                )
    elif event_name == "issue_comment" and action == "created":
        issue = payload["issue"]
        comment = payload["comment"]
        events.extend(
            _comment_events(
                config,
                repo=repo,
                comment_id=str(comment["id"]),
                author=(comment.get("user") or {}).get("login", ""),
                body=comment.get("body") or "",
                created_at=parse_ts(comment.get("created_at")),
                url=comment.get("html_url", ""),
                owner_number=issue["number"],
                on_pr="pull_request" in issue,
                observed_at=observed_at,
                ingress=ingress,
                source_record={"comment": comment},
            )
        )
    elif event_name == "pull_request_review_comment" and action == "created":
        comment = payload["comment"]
        events.extend(
            _comment_events(
                config,
                repo=repo,
                comment_id=str(comment["id"]),
                author=(comment.get("user") or {}).get("login", ""),
                body=comment.get("body") or "",
                created_at=parse_ts(comment.get("created_at")),
                url=comment.get("html_url", ""),
                owner_number=payload["pull_request"]["number"],
                on_pr=True,
                observed_at=observed_at,
                ingress=ingress,
                source_record={"comment": comment},
            )
        )
    elif event_name == "pull_request":
        pr = payload["pull_request"]
        n = pr["number"]
        if action == "opened":
            created = pr.get("created_at", "")
            events.append(
                make_event(
                    "pr.opened",
                    occurred_at=parse_ts(created),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:opened@{created}",
                    source_record={"pull_request": pr},
                    ingress=ingress,
                    repo=repo,
                    refs=_pr_refs(pr),
                    summary=f"{repo}#{n} PR opened: {pr.get('title', '')}",
                )
            )
        elif action in ("synchronize", "reopened"):
            sha = (pr.get("head") or {}).get("sha", "")
            events.append(
                make_event(
                    "pr.updated",
                    occurred_at=parse_ts(pr.get("updated_at")),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:updated@{sha}",
                    source_record={"pull_request": pr},
                    ingress=ingress,
                    repo=repo,
                    refs=_pr_refs(pr),
                    summary=f"{repo}#{n} PR updated (head {sha[:7]})",
                )
            )
        elif action == "closed":
            if pr.get("merged"):
                merged_at = pr.get("merged_at", "")
                events.append(
                    make_event(
                        "pr.merged",
                        occurred_at=parse_ts(merged_at),
                        observed_at=observed_at,
                        provenance="observed",
                        source_key=f"github:{repo}:pr:{n}:merged@{merged_at}",
                        source_record={"pull_request": pr},
                        ingress=ingress,
                        repo=repo,
                        refs=_pr_refs(pr),
                        summary=f"{repo}#{n} PR merged: {pr.get('title', '')}",
                    )
                )
            else:
                updated = pr.get("updated_at", "")
                events.append(
                    make_event(
                        "pr.closed",
                        occurred_at=parse_ts(updated),
                        observed_at=observed_at,
                        provenance="observed",
                        source_key=f"github:{repo}:pr:{n}:closed@{updated}",
                        source_record={"pull_request": pr},
                        ingress=ingress,
                        repo=repo,
                        refs=_pr_refs(pr),
                        summary=f"{repo}#{n} PR closed unmerged: {pr.get('title', '')}",
                    )
                )
    return events


# ----------------------------------------------------------------
# Poll intake (reconciliation fallback) — diffing sources.py
# records read through the GitHubSource protocol. Snapshots are
# held as record_dicts, so the state stays JSON-serializable and
# the diff reads one vocabulary on both sides.
