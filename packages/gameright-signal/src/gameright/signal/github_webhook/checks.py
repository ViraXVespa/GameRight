from __future__ import annotations
from typing import Callable
from gameright.core.watchverdict import verdict_for_runs
from ..envelope import Event, make_event
from ..githubadapter import (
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


#: The claims record's read the settled-green wake
#: addresses through (GR #1538): (repo, PR number) ->
#: ``{"holder": agent, "issue": number}`` for the seat
#: holding an issue the PR references, or None when no
#: claim stands (or the read failed — the wake degrades
#: to silence, never to a guessed address). Supplied by
#: the deployment (the live source's ``holder_for``, its
#: judgment in ``ciwake``); tests supply a stub.
HolderReader = Callable[[str, int], dict | None]


def _issue_refs(issue: dict) -> dict:
    return {"issue": issue["number"], "url": issue.get("html_url", "")}


def _pr_refs(pr: dict) -> dict:
    """A PR movement's refs: the routing facts, and — since
    GR #1698 — the verdict's facts. The journal persists the
    envelope, never the source record (the record stands
    hashed in source_hash, by the envelope's design), so
    the facts a journal-side composition reads must ride
    the refs the derivation already stamps: the head, the
    state, the merge instant, the mergeability reading
    (the record's own word where it carries one, the
    definite flag beside it), and the draft hold. The
    serve's pr-verdict composition reads exactly these."""
    refs = {
        "pr": pr["number"],
        "url": pr.get("html_url", ""),
        "head_sha": (pr.get("head") or {}).get("sha", ""),
        "state": pr.get("state", ""),
        "merged": bool(pr.get("merged")),
        "merged_at": pr.get("merged_at") or "",
        "merge_commit_sha": pr.get("merge_commit_sha") or "",
        "draft": bool(pr.get("draft")),
    }
    word = pr.get("mergeable_state")
    if isinstance(word, str) and word:
        refs["mergeable_state"] = word
    flag = pr.get("mergeable")
    if isinstance(flag, bool):
        refs["mergeable"] = flag
    return refs


def _check_run_events(
    payload: dict,
    *,
    observed_at: float,
    checks_reader: ChecksReader | None,
    holder_reader: HolderReader | None = None,
) -> list[Event]:
    """The settlement derivation (GR #1479, GR #1538,
    GR #1698): a
    completed check run's delivery, judged against its
    head's whole check set. The terminal rule is the
    verdict core's own: every suite for the head completed
    with its run count met, and every known run completed
    — a run carrying a conclusion on an uncompleted status
    is the glitch shape and holds the verdict, never fires
    it. Every settlement emits its record, ``ci.settled``,
    once per PR standing on the head, holder-free. A
    settled red emits ``ci.red``, once per PR
    standing on the head, under the poll path's source
    key. A settled green emits ``ci.wake``, once per PR
    standing on the head whose holding the claims record
    names — the holder resolved live through
    ``holder_reader`` in the settlement's own moment, so
    a claim released before the settlement wakes no one;
    an unheld settled green, and any settled green with
    no holder reader wired, wakes no one — its record
    stands regardless."""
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
    if not verdict["settled"]:
        return []
    # The settlement's record (GR #1698): every settled
    # head writes its fact, holder-free, before any
    # routing form fires — the serve's pr-verdict
    # composition reads these, and an unheld green would
    # otherwise leave no record at all. The key carries
    # the verdict word, so a re-run flip on the same head
    # lands as its own movement; a same-verdict
    # re-settlement collapses to the first record, the
    # journal's dedupe discipline, as ci.red's does.
    word = verdict["verdict"]
    record = {"check_run": run, "checks": {"runs": runs, "suites": suites}}
    settled_events: list[Event] = []
    for number in candidates:
        refs = {
            "pr": number,
            "url": f"https://github.com/{repo}/pull/{number}",
            "checks_state": "success" if word == "green" else "failure",
            "head_sha": sha,
            "verdict": word,
            # The settlement's evidence, riding the refs
            # because the journal persists the envelope and
            # never the source record: the reduced run facts
            # the serve's composition re-judges (GR #1698).
            "runs": runs,
        }
        if word == "red":
            refs["failing"] = [fact["name"] for fact in verdict["failing"]]
            names = ", ".join(
                f"{fact['name']} ({fact['conclusion']})"
                for fact in verdict["failing"]
            )
            summary = f"{repo}#{number} CI settled red on {sha[:7]}: {names}"
        else:
            summary = f"{repo}#{number} CI settled green on {sha[:7]}"
        settled_events.append(
            make_event(
                "ci.settled",
                occurred_at=parse_ts(run.get("completed_at")),
                observed_at=observed_at,
                provenance="observed",
                source_key=f"github:{repo}:pr:{number}:ci.settled:{word}@{sha}",
                source_record=record,
                ingress="github-webhook",
                repo=repo,
                refs=refs,
                summary=summary,
            )
        )
    if verdict["verdict"] == "green":
        if holder_reader is None:
            return settled_events
        wakes: list[Event] = []
        for number in candidates:
            holding = holder_reader(repo, number)
            if not holding or not holding.get("holder"):
                continue
            holder = str(holding["holder"])
            issue = int(holding["issue"])
            wakes.append(
                make_event(
                    "ci.wake",
                    occurred_at=parse_ts(run.get("completed_at")),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{number}:ci.wake@{sha}",
                    source_record={"check_run": run, "checks": {"runs": runs, "suites": suites}},
                    ingress="github-webhook",
                    repo=repo,
                    refs={
                        "pr": number,
                        "url": f"https://github.com/{repo}/pull/{number}",
                        "issue": issue,
                        "holder": holder,
                        "checks_state": "success",
                        "head_sha": sha,
                        "runs": runs,
                    },
                    summary=f"{repo}#{number} CI settled green on {sha[:7]}: wake for {holder} (holding {repo}#{issue})",
                )
            )
        return settled_events + wakes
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
                    "runs": runs,
                },
                summary=f"{repo}#{number} CI red (settled red on {sha[:7]}: {names})",
            )
        )
    return settled_events + events
