"""The PR watcher's verdict core (issue #616): pure logic
over payloads — no I/O, no clock of its own, no network.

The watcher exists so the verify-and-merge loop stops
polling CI state: GitHub's webhooks are the trigger, and
this module is the brain every trigger path shares — the
webhook service (``watchserve``), the reconciler (``watch
reconcile``), and the fixture tests all judge through
these functions, so a verdict cannot differ by door.

Two constraints from the day's evidence bind the core:
check-runs are the only state read (the legacy combined
status is never consulted — on these repos it answers
"pending" forever), and a settled state or no event — a
run carrying a conclusion while its status is not
``completed`` (PR #2026's roadmap run sat exactly there
for ~20 minutes) is self-contradictory: not terminal,
never a fire. Terminal means every known run completed
and the suite counts agree.

The green set is ``{success, skipped, neutral}``: skipped
is a green PR's own shape (conditional jobs skip), so a
watcher that fired red on a skip would cry red on every
PR. Any other completed conclusion is red, and the event
names every failing run. State is one JSON-shaped dict,
threaded explicitly through every call, so tests can
replay a recorded delivery sequence."""
from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timezone

GREEN_CONCLUSIONS = ("success", "skipped", "neutral")
EVENT_KIND = "watch-event"
EVENT_VERSION = 1


def verify_signature(secret: str, body: bytes, header: str | None) -> bool:
    """True when ``header`` is GitHub's HMAC-SHA256
    signature (``sha256=<hex>``) of ``body`` under
    ``secret``. Missing or malformed is False, never an
    exception: unsigned deliveries are refused."""
    if not secret or not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header[len("sha256="):].strip())


def verdict_for_runs(runs: list[dict]) -> dict:
    """The settling judgement over ``{name, status,
    conclusion}`` run facts: ``settled``, the ``verdict``
    when settled, the ``failing`` runs a red event names,
    and ``inconsistent`` — the glitch shape (a conclusion
    on an uncompleted status), held, never fired on. An
    empty set is never settled."""
    failing = []
    inconsistent = False
    settled = bool(runs)
    for run in runs:
        status = run.get("status") or ""
        conclusion = run.get("conclusion")
        if conclusion is not None and status != "completed":
            inconsistent = True
            settled = False
        elif status != "completed":
            settled = False
        elif conclusion not in GREEN_CONCLUSIONS:
            failing.append({"name": run.get("name") or "", "conclusion": conclusion})
    if not settled:
        return {"settled": False, "verdict": None, "failing": [], "inconsistent": inconsistent}
    return {
        "settled": True,
        "verdict": "red" if failing else "green",
        "failing": failing,
        "inconsistent": False,
    }


def new_state() -> dict:
    """A fresh watch state."""
    return {"version": 1, "registrations": [], "runs": {}, "suites": {}, "fired": []}


def _drop(state: dict, repo: str, pr: int) -> bool:
    before = len(state["registrations"])
    state["registrations"] = [
        r for r in state["registrations"] if not (r["repo"] == repo and int(r["pr"]) == int(pr))
    ]
    return len(state["registrations"]) != before


def register(state: dict, repo: str, pr: int, destination: str, branch: str = "") -> dict:
    """Add (or replace) one PR's registration and return
    it: repo, PR number, and where its event goes."""
    _drop(state, repo, pr)
    entry = {"repo": repo, "pr": int(pr), "destination": destination, "branch": branch or ""}
    state["registrations"].append(entry)
    return entry


def unregister(state: dict, repo: str, pr: int) -> bool:
    """Remove one PR's registration; True when one stood."""
    return _drop(state, repo, pr)


def find_registration(state: dict, repo: str, pr: int) -> dict | None:
    for entry in state["registrations"]:
        if entry["repo"] == repo and int(entry["pr"]) == int(pr):
            return entry
    return None


def _iso(now: datetime | None) -> str:
    moment = now if now is not None else datetime.now(timezone.utc)
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _event(state, entry, sha, verdict, runs_count, source, now) -> dict | None:
    """The one event record for a settled transition, or
    None when this (repo, pr, sha, verdict) already fired.
    A verdict flip on the same sha (a re-run) is a new
    transition and fires its new verdict."""
    key = f"{entry['repo']}|{entry['pr']}|{sha}|{verdict['verdict']}"
    if key in state["fired"]:
        return None
    state["fired"].append(key)
    return {
        "kind": EVENT_KIND,
        "version": EVENT_VERSION,
        "repo": entry["repo"],
        "pr": int(entry["pr"]),
        "head_sha": sha,
        "verdict": verdict["verdict"],
        "failing": verdict["failing"],
        "runs": runs_count,
        "destination": entry["destination"],
        "source": source,
        "fired_at": _iso(now),
    }


def _resolve(state, repo, prs, branch) -> list[dict]:
    """The registrations an event set belongs to: named by
    the payloads' pull_requests when they carry any, else
    by the registration's recorded head branch."""
    regs = [r for r in state["registrations"] if r["repo"] == repo]
    if prs:
        return [r for r in regs if int(r["pr"]) in prs]
    if branch:
        return [r for r in regs if r.get("branch") and r["branch"] == branch]
    return []


def _evaluate(state, repo, sha, source, now) -> list[dict]:
    """Fire what the facts for one (repo, sha) now settle.
    Every known suite for the sha must stand completed
    with its run count met."""
    suites = [s for s in state["suites"].values() if s["repo"] == repo and s["sha"] == sha]
    if not suites:
        return []
    runs = [r for r in state["runs"].values() if r["repo"] == repo and r["sha"] == sha]
    for suite in suites:
        if not suite["completed"] or suite["expected"] is None:
            return []
        if sum(1 for r in runs if r["suite"] == suite["id"]) < suite["expected"]:
            return []
    verdict = verdict_for_runs(runs)
    if not verdict["settled"]:
        return []
    prs: set[int] = set()
    branch = ""
    for fact in suites + runs:
        prs.update(fact["prs"])
        branch = branch or fact["branch"]
    events = []
    for entry in _resolve(state, repo, prs, branch):
        event = _event(state, entry, sha, verdict, len(runs), source, now)
        if event is not None:
            events.append(event)
    return events


def apply_event(state: dict, event_type: str, payload: dict, now: datetime | None = None) -> list[dict]:
    """Fold one webhook delivery (``check_run`` or
    ``check_suite``) into the state and return the events
    it settles (usually none). Other types change
    nothing."""
    repo = ((payload.get("repository") or {}).get("full_name")) or ""
    if not repo:
        return []
    if event_type == "check_run":
        run = payload.get("check_run") or {}
        suite = run.get("check_suite") or {}
        sha = run.get("head_sha") or ""
        if not sha or run.get("id") is None:
            return []
        pulls = run.get("pull_requests") or []
        branch = ""
        for pull in pulls:
            branch = ((pull.get("head") or {}).get("ref")) or branch
        state["runs"][f"{repo}|{suite.get('id')}|{run['id']}"] = {
            "repo": repo,
            "suite": suite.get("id"),
            "name": run.get("name") or "",
            "status": run.get("status") or "",
            "conclusion": run.get("conclusion"),
            "sha": sha,
            "prs": [p["number"] for p in pulls],
            "branch": branch,
        }
        return _evaluate(state, repo, sha, "webhook", now)
    if event_type == "check_suite":
        suite = payload.get("check_suite") or {}
        sha = suite.get("head_sha") or ""
        if not sha or suite.get("id") is None:
            return []
        state["suites"][f"{repo}|{suite['id']}"] = {
            "repo": repo,
            "id": suite["id"],
            "sha": sha,
            "expected": suite.get("latest_check_runs_count"),
            "completed": suite.get("status") == "completed" or payload.get("action") == "completed",
            "prs": [p["number"] for p in suite.get("pull_requests") or []],
            "branch": suite.get("head_branch") or "",
        }
        return _evaluate(state, repo, sha, "webhook", now)
    return []


def apply_check_runs(state: dict, repo: str, pr: int, payload: dict, now: datetime | None = None) -> list[dict]:
    """The reconciler's door into the same verdict: one
    ``get_check_runs`` read for one registered PR (the
    fallback for a missed delivery). Runs group by head
    sha, each group judged by ``verdict_for_runs``; a
    settled group fires unless the webhook already fired
    that verdict for that sha."""
    entry = find_registration(state, repo, pr)
    if entry is None:
        return []
    groups: dict[str, list[dict]] = {}
    for run in payload.get("check_runs") or []:
        fact = {k: run.get(k) or "" for k in ("name", "status")}
        fact["conclusion"] = run.get("conclusion")
        groups.setdefault(run.get("head_sha") or "", []).append(fact)
    events = []
    for sha, runs in groups.items():
        if not sha:
            continue
        verdict = verdict_for_runs(runs)
        if not verdict["settled"]:
            continue
        event = _event(state, entry, sha, verdict, len(runs), "reconcile", now)
        if event is not None:
            events.append(event)
    return events
