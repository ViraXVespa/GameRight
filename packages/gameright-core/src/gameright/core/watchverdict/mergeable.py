from __future__ import annotations
import hashlib
import hmac
from datetime import datetime, timezone
from .constants import EVENT_KIND, EVENT_VERSION, GREEN_CONCLUSIONS, _CLEAN_STATES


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


def mergeable_from_pr(pr) -> str:
    """``clean`` / ``conflicting`` / ``unknown`` from one
    pull-request read — the shape the desk's verification
    reads (the connector's pull request read): GitHub's
    ``mergeable_state`` word first (``dirty`` is the
    conflict; the clean words name mergeable states whose
    obstacle is not a conflict), then the ``mergeable``
    flag when no word stands. A definite ``false`` with
    no cleaner word is read as conflicting: the API pairs
    false with dirty in practice, and standing unknown on
    a definite answer would hide the very condition this
    field exists to surface. Anything unreadable — no
    word, no flag, not a read at all — stands ``unknown``,
    never guessed clean."""
    if not isinstance(pr, dict):
        return "unknown"
    named = pr.get("mergeable_state") or ""
    if named == "dirty":
        return "conflicting"
    if named in _CLEAN_STATES:
        return "clean"
    flag = pr.get("mergeable")
    if flag is True:
        return "clean"
    if flag is False:
        return "conflicting"
    return "unknown"


def note_mergeable(state: dict, repo: str, pr: int, value: str, sha: str = "") -> None:
    """Record the latest mergeable fact for one PR,
    keyed with the head sha it was read at. Only a
    definite answer is recorded: an ``unknown`` read is
    an absence of knowledge and never overwrites a
    standing fact."""
    if value not in ("clean", "conflicting"):
        return
    state.setdefault("mergeable", {})[f"{repo}|{int(pr)}"] = {
        "value": value,
        "sha": sha or "",
    }


def mergeable_for(state: dict, repo: str, pr: int, sha: str) -> str:
    """The mergeable field for a firing at ``sha``: the
    recorded fact when it was read at that head, else
    ``unknown`` — a fact read at another head is about a
    different PR in every way that matters here."""
    fact = (state.get("mergeable") or {}).get(f"{repo}|{int(pr)}")
    if not fact:
        return "unknown"
    if fact.get("sha") and sha and fact["sha"] != sha:
        return "unknown"
    return fact.get("value") or "unknown"


def new_state() -> dict:
    """A fresh watch state."""
    return {
        "version": 1,
        "registrations": [],
        "runs": {},
        "suites": {},
        "fired": [],
        "mergeable": {},
        "label_stale": {},
        "base_fact": {},
        "stale_course": {},
        "reconciled": [],
        "reconcile_failures": {},
        "main": {},
        "residuals": {},
    }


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


def _event(state, entry, sha, verdict, runs_count, source, now, mergeable="unknown") -> dict | None:
    """The one event record for a settled transition, or
    None when this (repo, pr, sha, verdict) already fired.
    A verdict flip on the same sha (a re-run) is a new
    transition and fires its new verdict. The record
    carries the mergeable field beside the verdict —
    the fact as it stood at the firing head."""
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
        "mergeable": mergeable,
        "failing": verdict["failing"],
        "runs": runs_count,
        "destination": entry["destination"],
        "source": source,
        "fired_at": _iso(now),
    }
