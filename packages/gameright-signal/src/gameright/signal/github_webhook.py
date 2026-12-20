"""The GitHub adapter's webhook intake (plan §3.1): one
delivery mapped to envelope events, with the same source
identities the polling deriver produces, so a movement both
paths see is one event to the router. The subscribed set
includes ``issue_comment`` and pull-request review comments,
not only state changes.

A ``check_run`` delivery derives one event only (GR #1479):
the settled red. One run's conclusion is not a settlement,
so the delivery itself is judged against the head's whole
check set, read live through the caller's ``checks_reader``
— every suite for the head completed with its run count
met, and the watcher's verdict core (``gameright.core.
watchverdict``, the brain every trigger path shares, so a
verdict cannot differ by door) settled on the runs. Settled
red emits ``ci.red`` under the poll path's own source key,
so the two paths' settled reds are one event to the router;
red-so-far and settled green emit nothing. Without a reader
the delivery derives nothing, exactly as before: a bare
intake has no GitHub read configured, and no settlement is
ever fabricated from the delivery alone.

Split from githubadapter.py at the file cap: webhook intake,
poll differ, and live source are the module's three named
joints. The comment derivation both paths share stays in
githubadapter.py, where the poll path also consumes it.
"""

from __future__ import annotations

from typing import Callable

from gameright.core.watchverdict import verdict_for_runs

from .envelope import Event, make_event
from .githubadapter import (
    CLAIM_LABEL,
    CLAIM_VIA_LABEL,
    AdapterConfig,
    _comment_events,
    parse_ts,
)

#: The live check-set read the settled-red derivation judges
#: through: (repo, head sha) -> (run facts, suite facts), or
#: None when the read failed. Run facts carry ``name``,
#: ``status``, ``conclusion`` in the REST words the verdict
#: core speaks, plus the ``suite`` each run belongs to; suite
#: facts carry ``id``, ``status`` and ``expected`` (the
#: suite's own run count). Supplied by the deployment (the
#: live source's ``checks_for``); tests supply a stub.
ChecksReader = Callable[[str, str], tuple[list[dict], list[dict]] | None]


# ----------------------------------------------------------------


def _issue_refs(issue: dict) -> dict:
    return {"issue": issue["number"], "url": issue.get("html_url", "")}


def _pr_refs(pr: dict) -> dict:
    return {"pr": pr["number"], "url": pr.get("html_url", "")}


def _check_run_events(
    payload: dict,
    *,
    observed_at: float,
    checks_reader: ChecksReader | None,
) -> list[Event]:
    """The settled-red derivation (GR #1479): a completed
    check run's delivery, judged against its head's whole
    check set. The terminal rule is the verdict core's own:
    every suite for the head completed with its run count
    met, and every known run completed — a run carrying a
    conclusion on an uncompleted status is the glitch shape
    and holds the verdict, never fires it. Only a settled
    red emits, once per PR standing on the head, under the
    poll path's source key."""
    if checks_reader is None or payload.get("action") != "completed":
        return []
    run = payload.get("check_run") or {}
    sha = run.get("head_sha") or ""
    if not sha:
        return []
    repo = (payload.get("repository") or {}).get("full_name", "")
    candidates = []
    for pr in run.get("pull_requests") or []:
        if (pr.get("head") or {}).get("sha") != sha:
            continue
        number = pr.get("number")
        if number is not None:
            candidates.append(int(number))
    if not candidates:
        return []
    facts = checks_reader(repo, sha)
    if facts is None:
        return []
    runs, suites = facts
    if not suites:
        return []
    for suite in suites:
        if suite.get("status") != "completed" or suite.get("expected") is None:
            return []
        if sum(1 for r in runs if r.get("suite") == suite.get("id")) < suite["expected"]:
            return []
    verdict = verdict_for_runs(runs)
    if not verdict["settled"] or verdict["verdict"] != "red":
        return []
    failing = verdict["failing"]
    names = ", ".join(
        f"{fact['name']} ({fact['conclusion']})" for fact in failing
    )
    events: list[Event] = []
    for number in candidates:
        events.append(
            make_event(
                "ci.red",
                occurred_at=parse_ts(run.get("completed_at")),
                observed_at=observed_at,
                provenance="observed",
                source_key=f"github:{repo}:pr:{number}:ci.red@{sha}",
                source_record={"check_run": run, "checks": {"runs": runs, "suites": suites}},
                ingress="github-webhook",
                repo=repo,
                refs={
                    "pr": number,
                    "url": f"https://github.com/{repo}/pull/{number}",
                    "checks_state": "failure",
                    "head_sha": sha,
                    "failing": [fact["name"] for fact in failing],
                },
                summary=f"{repo}#{number} CI red (settled red on {sha[:7]}: {names})",
            )
        )
    return events


def events_from_webhook(
    config: AdapterConfig,
    event_name: str,
    payload: dict,
    *,
    observed_at: float,
    checks_reader: ChecksReader | None = None,
) -> list[Event]:
    """Derive envelope events from one webhook delivery.

    ``event_name`` is the X-GitHub-Event value; ``payload`` the
    parsed JSON body. Deliveries outside the subscribed set derive
    nothing. ``checks_reader`` is the live check-set read the
    ``check_run`` derivation judges through (see the module
    docstring); without one, a check-run delivery derives nothing.
    """
    repo = (payload.get("repository") or {}).get("full_name", "")
    action = payload.get("action", "")
    ingress = "github-webhook"
    events: list[Event] = []

    if event_name == "check_run":
        events.extend(
            _check_run_events(payload, observed_at=observed_at, checks_reader=checks_reader)
        )
    elif event_name == "issues":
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
