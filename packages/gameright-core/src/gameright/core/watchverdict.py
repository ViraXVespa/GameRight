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
replay a recorded delivery sequence.

Beside the verdict rides the mergeable condition (issue
#654): green earned against a stale base is green the
desk cannot merge — DepthDriver #2031 sat exactly there,
checks all passing while the PR stood conflicting, and
nothing in its check state said so. So every event
record carries a ``mergeable`` field — ``clean``,
``conflicting`` or ``unknown`` — read from the pull
request's own mergeable state, never folded into the
verdict: the verdict judges the checks alone, and a
settled-green PR standing conflicting fires its own
named transition, "green, unmergeable: main moved",
with the remedy on the event. The watcher surfaces; the
repair stays the owning desk's, under its own authority
— this module never merges, pushes, or resolves.

Beside the verdict also rides the label-staleness
condition (issue #669, #655 part 3): a waiting PR whose
claimed changelog label a landing ahead of it has taken
learns it as its own named transition, "entry label
stale: the chain moved", with the remedy on the event.
The fact is read from the live chain and the PR's entry
set through the changelog machinery's own derivation
(the read lives in ``watchact``, where the git hands
are); this core only records the fact and fires on it.
The condition exists for claimed names only: an entry
under the versionless working name claims no number,
so there is nothing for the chain to take — the
condition retires with the claimed form. Surface and
trigger only, here as everywhere in the watcher: the
correction is the landing step's and the reconcile
act's, never the watcher's.

Beside the verdict also rides the generated-staleness
condition (issue #1846): a settled-red PR whose only
failing check is the generated-surfaces job (``setup
verify``'s CI form) is very often not broken by its own
hand — a landing on the base moved a generated surface's
source, and the PR's merge tree pairs the new source
with the surface as its branch carries it. That state
has its own named transition, "red, generated stale:
main moved", and the reconciler's act is its remedy
too: the same merge-in and re-derivation, with the
registry surfaces regenerated over the merged tree and
the composed tree read by the verify read itself
before anything pushes. The condition is completed by
a fact the check runs cannot carry — that the base
actually moved under the head — so, like the
label-staleness condition, it is completed by a read:
the base fact (``note_base_fact``), the head's
merge-base with the base and the base's standing head,
read from the host's compare read and noted through
the reconcile path. A head the reconciler itself
produced is excluded: its red already flags as
red-on-reconciled, and the act never answers its own
product. Surface and trigger only, here as everywhere
in the watcher: the cure is the reconcile act's, never
the watcher's.

Beside the verdict also rides the waiting-conflicted
condition (issue #1576): a PR still waiting on its
checks — no verdict stands fired for its head — whose
mergeable fact reads conflicting. Neither settled
condition can speak for it: the green-unmergeable pair
needs the green, and the settled events wake the holder
only when the checks settle, which a conflict can hold
off indefinitely (the specimen stood with its required
checks pending behind the conflict, and the state was
first learned from the Author's screenshot). Like the
label-staleness condition, a mergeable read completes
this one on its own — no verdict is required and none
is implied — and once a verdict does fire for the head,
the verdict family owns it. The transition is the
reconciler's trigger in its waiting form: the
mechanical classes are corrected in place by the same
hands, and a conflict that is not mechanical flags to
the holder through the act, so the holder is woken with
the conflict named either way.

Beside the verdict also rides the stale-course
condition (issue #1929): a settled-red PR whose failing
checks speciate — each from its own lines, never its
name alone — as the generated/baseline staleness class
alone: the baselines judge's refusals and forked record
chains, generated surfaces standing behind their
sources, the catalogs class of stale derived content,
the size checks' moved ratchets. That red is wider
than the generated-stale condition's one named check
(the specimen's red spanned four checks carrying two
grounds), and no fact the check runs carry speciates
it, so, like the label-staleness condition, it is
completed by a read: the speciation read
(``note_stale_course``), the course command's own
reading of every failing check's lines against the
staleness tells, noted through the course's door. A
head the reconciler itself produced is excluded: its
red already flags as red-on-reconciled, and the act
never answers its own product. The transition is the
reconciler's trigger in its course form (``watch
reconcile-course``): the act serves it with the
registry regeneration on every act, the verify read
over the composed tree, and the course's re-proof of
the failing checks' local forms before anything
pushes — a speciation the re-proof overturns (a real
defect standing under the staleness) stops the course
with nothing pushed. Surface and trigger only, here
as everywhere in the watcher: the cure is the
reconcile act's, never the watcher's.
"""
from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timezone

GREEN_CONCLUSIONS = ("success", "skipped", "neutral")
EVENT_KIND = "watch-event"
EVENT_VERSION = 1
UNMERGEABLE = "green-unmergeable"
UNMERGEABLE_TITLE = "green, unmergeable: main moved"
UNMERGEABLE_REMEDY = (
    "the reconciler merges the base branch in, re-derives "
    "what conflicts at landing, pushes, and lets a fresh "
    "CI round settle on the reconciled head"
)
LABEL_STALE = "entry-label-stale"
LABEL_STALE_TITLE = "entry label stale: the chain moved"
LABEL_STALE_REMEDY = (
    "the landing step corrects the label when the PR "
    "lands (doc changelog land); or the entry takes the "
    "versionless working name (next-<slug>.md) and "
    "claims nothing"
)
GENERATED_STALE = "generated-stale"
GENERATED_STALE_TITLE = "red, generated stale: main moved"
GENERATED_STALE_REMEDY = (
    "the reconciler merges the base branch in, regenerates "
    "the generated surfaces over the merged tree, re-derives "
    "the baselines at landing, reads the composed tree with "
    "the verify read, pushes, and lets a fresh CI round "
    "settle on the reconciled head"
)
# The generated-surfaces check's run name, as the setup
# ci generator writes the job (issue #1307): the one
# verify-only read over every declared surface. The
# generated-staleness condition reads the failing set
# for exactly this name.
GENERATED_CHECK_NAME = "generated"
WAITING_CONFLICTED = "waiting-conflicted"
WAITING_CONFLICTED_TITLE = "waiting, conflicted: main moved"
WAITING_CONFLICTED_REMEDY = (
    "the reconciler merges the base branch in, regenerates "
    "the generated surfaces over the merged tree, re-derives "
    "the baselines at landing, reads the composed tree with "
    "the verify read, pushes, and lets a fresh CI round "
    "settle on the reconciled head"
)
STALE_COURSE = "stale-course"
STALE_COURSE_TITLE = "red, staleness alone: main moved"
STALE_COURSE_REMEDY = (
    "the reconciler merges the base branch in, regenerates "
    "the generated surfaces over the merged tree, re-derives "
    "the baselines at landing, re-proves the failing checks' "
    "local forms over the composed tree, pushes, and lets a "
    "fresh CI round settle on the reconciled head"
)
# The flag — reserved for valid issues (the Author's
# amendment, 2026-12-14): the routine main-moved case is
# reconciled by the system and never flagged; a flag
# names the issue the reconciliation met, not the state
# it met it in. Classes:
FLAG_TRANSITION = "watch-flag"
FLAG_CONTENT_CONFLICT = "content-conflict"
FLAG_RED_ON_RECONCILED = "red-on-reconciled"
FLAG_BASELINE_BEYOND_GROWTH = "baseline-beyond-growth"
FLAG_REPEATED_FAILURE = "repeated-reconciliation-failure"
FLAG_GENERATED_STILL_STALE = "generated-still-stale"
FLAG_COURSE_DEFECT = "course-defect"
# What clears a beyond-growth flag, standing on the
# flag record itself (issue #701): the check's expected
# remedy, named where the refusal fires — the raise is
# the exception, not the way forward.
BEYOND_GROWTH_REMEDY = (
    "the page trimmed or split so the merged tree "
    "measures within the union of the claims; or a "
    "raise recorded under the standing override "
    "(--allow-raise with its reason and --raise-issue), "
    "the named exception"
)
# A PR whose reconciliation has failed this many times
# stops being retried: the next trigger flags the
# repetition itself.
MAX_RECONCILE_FAILURES = 2
# GitHub's mergeable_state words that carry no conflict:
# the PR merges (unstable/behind/blocked are mergeable
# states whose obstacle is not a conflict; draft is the
# author's own hold). Only "dirty" names a conflict.
_CLEAN_STATES = ("clean", "unstable", "behind", "blocked", "has_hooks", "draft")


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


def _unmergeable_transition(state, entry, sha, source, now) -> list[dict]:
    """The named transition — "green, unmergeable: main
    moved" — as its own event record, or nothing. It
    fires when the green verdict stands fired for this
    head and the mergeable fact at this head is
    ``conflicting``, whichever of the two landed second:
    the settle that completes the pair fires it. Dedup
    is per (repo, pr, head, condition): the transition
    fires at most once for a head, so a conflicting fact
    re-read or re-delivered for the same head fires
    nothing; a new head is a new condition and may fire
    again. The transition is the reconciler's trigger
    (``watch reconcile-act``): the routine case is
    repaired by the system and never reaches a human;
    the remedy on the event names the act it triggers."""
    repo, pr = entry["repo"], int(entry["pr"])
    if not sha:
        return []
    if f"{repo}|{pr}|{sha}|green" not in state["fired"]:
        return []
    if mergeable_for(state, repo, pr, sha) != "conflicting":
        return []
    key = f"{repo}|{pr}|{sha}|{UNMERGEABLE}"
    if key in state["fired"]:
        return []
    state["fired"].append(key)
    return [
        {
            "kind": EVENT_KIND,
            "version": EVENT_VERSION,
            "repo": repo,
            "pr": pr,
            "head_sha": sha,
            "verdict": "green",
            "mergeable": "conflicting",
            "transition": UNMERGEABLE,
            "title": UNMERGEABLE_TITLE,
            "remedy": UNMERGEABLE_REMEDY,
            "destination": entry["destination"],
            "source": source,
            "fired_at": _iso(now),
        }
    ]


def note_label_stale(state: dict, repo: str, pr: int, sha: str, stale: list) -> None:
    """Record one label-staleness read for one PR: the
    stale claimed labels the read found at ``sha`` —
    each ``{name, claimed, assigned}``, the label the
    chain has taken and the label the landing step's
    plan assigns in its place. A read is a definite
    answer for its head, so an empty list is recorded
    too: it is the positive knowledge that no claim
    stood stale at that head. A read at another head
    answers nothing about this one."""
    state.setdefault("label_stale", {})[f"{repo}|{int(pr)}"] = {
        "sha": sha or "",
        "stale": list(stale),
    }


def label_stale_for(state: dict, repo: str, pr: int, sha: str) -> list | None:
    """The stale claims a read recorded for ``sha``, or
    None when no read stands for that head — the read
    has not run, or ran at another head."""
    fact = (state.get("label_stale") or {}).get(f"{repo}|{int(pr)}")
    if not fact or not sha or fact.get("sha") != sha:
        return None
    return fact.get("stale") or []


def note_base_fact(state: dict, repo: str, pr: int, sha: str, base_head: str, merge_base: str) -> None:
    """Record one base fact for one PR: at head ``sha``,
    the base branch stood at ``base_head`` and the
    head's merge-base with the base was ``merge_base``
    — the host's compare read, carried into the state
    through the reconcile path (``watch reconcile
    --base-fact``). A read is a definite answer for its
    head, so a still base (``merge_base == base_head``:
    the head already contains the base) is recorded
    too: it is the positive knowledge that no landing
    stands between the head and the base. A read at
    another head answers nothing about this one."""
    state.setdefault("base_fact", {})[f"{repo}|{int(pr)}"] = {
        "sha": sha or "",
        "base_head": base_head or "",
        "merge_base": merge_base or "",
    }


def base_fact_for(state: dict, repo: str, pr: int, sha: str) -> dict | None:
    """The base fact a read recorded for ``sha``, or
    None when no read stands for that head — the read
    has not run, or ran at another head."""
    fact = (state.get("base_fact") or {}).get(f"{repo}|{int(pr)}")
    if not fact or not sha or fact.get("sha") != sha:
        return None
    return fact


def note_stale_course(state: dict, repo: str, pr: int, sha: str, failing: list) -> None:
    """Record one speciation read for one PR (issue
    #1929): at head ``sha``, every failing check in
    ``failing`` — each ``{name, species, tests}``, the
    species the read named from the check's own lines
    and the board-named failing tests it carried —
    speciated as the staleness class. The read is the
    course command's own (``watchcourse.speciate``):
    a check whose lines no staleness tell names never
    stands in this list, because the read that met it
    stopped the course before any note was taken. A
    read is a definite answer for its head; a read at
    another head answers nothing about this one."""
    state.setdefault("stale_course", {})[f"{repo}|{int(pr)}"] = {
        "sha": sha or "",
        "failing": list(failing),
    }


def stale_course_for(state: dict, repo: str, pr: int, sha: str) -> list | None:
    """The speciated failing set a read recorded for
    ``sha``, or None when no read stands for that
    head — the read has not run, or ran at another
    head."""
    fact = (state.get("stale_course") or {}).get(f"{repo}|{int(pr)}")
    if not fact or not sha or fact.get("sha") != sha:
        return None
    return fact.get("failing") or []


def _label_stale_transition(state, entry, sha, source, now) -> list[dict]:
    """The named transition — "entry label stale: the
    chain moved" — as its own event record, or nothing.
    It fires when a label-staleness read stands recorded
    for this head with at least one stale claim: unlike
    the green-unmergeable pair, the read completes the
    condition on its own, so the read's door
    (``watch label-check``) is the trigger. No verdict
    is required and none is implied — the record stands
    beside the verdict, in the mergeable condition's
    family. Dedup is per (repo, pr, head, condition):
    a re-read at the same head fires nothing; a new head
    whose claim still stands stale is a new condition
    and fires again. The event names each stale claim
    and the remedy — surface and trigger only: the
    correction is the landing step's (or the reconcile
    act's), never the watcher's."""
    repo, pr = entry["repo"], int(entry["pr"])
    if not sha:
        return []
    stale = label_stale_for(state, repo, pr, sha)
    if not stale:
        return []
    key = f"{repo}|{pr}|{sha}|{LABEL_STALE}"
    if key in state["fired"]:
        return []
    state["fired"].append(key)
    return [
        {
            "kind": EVENT_KIND,
            "version": EVENT_VERSION,
            "repo": repo,
            "pr": pr,
            "head_sha": sha,
            "verdict": "",
            "mergeable": mergeable_for(state, repo, pr, sha),
            "transition": LABEL_STALE,
            "title": LABEL_STALE_TITLE,
            "remedy": LABEL_STALE_REMEDY,
            "stale": stale,
            "destination": entry["destination"],
            "source": source,
            "fired_at": _iso(now),
        }
    ]


def _generated_stale_transition(state, entry, sha, verdict, source, now) -> list[dict]:
    """The named transition — "red, generated stale:
    main moved" — as its own event record, or nothing.
    It fires when three facts stand together for a
    head: the red verdict stands fired for it; the
    verdict's failing set is exactly the
    generated-surfaces check; and a base fact recorded
    for the head shows the base moved under it (the
    merge-base is not the base's standing head — a
    landing stands between the head and the base). A
    head the reconciler produced is excluded: its red
    flags as red-on-reconciled beside the verdict, and
    the act never answers its own product. Dedup is
    per (repo, pr, head, condition): the settle or the
    read that completes the triple fires it, whichever
    lands second; a re-read at the same head fires
    nothing, and a new head is a new condition. The
    transition is the reconciler's trigger (``watch
    reconcile-act``) in its generated form: the routine
    case is repaired by the system and never reaches a
    human; the remedy on the event names the act."""
    repo, pr = entry["repo"], int(entry["pr"])
    if not sha or verdict.get("verdict") != "red":
        return []
    if f"{repo}|{pr}|{sha}|red" not in state["fired"]:
        return []
    failing = verdict.get("failing") or []
    if len(failing) != 1 or (failing[0].get("name") or "") != GENERATED_CHECK_NAME:
        return []
    if sha in reconciled_shas(state, repo, pr):
        return []
    fact = base_fact_for(state, repo, pr, sha)
    if not fact:
        return []
    base_head, merge_base = fact.get("base_head") or "", fact.get("merge_base") or ""
    if not base_head or not merge_base or base_head == merge_base:
        return []
    key = f"{repo}|{pr}|{sha}|{GENERATED_STALE}"
    if key in state["fired"]:
        return []
    state["fired"].append(key)
    return [
        {
            "kind": EVENT_KIND,
            "version": EVENT_VERSION,
            "repo": repo,
            "pr": pr,
            "head_sha": sha,
            "verdict": "red",
            "mergeable": mergeable_for(state, repo, pr, sha),
            "transition": GENERATED_STALE,
            "title": GENERATED_STALE_TITLE,
            "remedy": GENERATED_STALE_REMEDY,
            "base_head": base_head,
            "merge_base": merge_base,
            "destination": entry["destination"],
            "source": source,
            "fired_at": _iso(now),
        }
    ]


def _stale_course_transition(state, entry, sha, source, now) -> list[dict]:
    """The named transition — "red, staleness alone:
    main moved" — as its own event record, or nothing
    (issue #1929). It fires when two facts stand
    together for a head: the red verdict stands fired
    for it, and a speciation read recorded for the
    head names every failing check as the staleness
    class, each speciated from its own lines. Unlike
    the green-unmergeable pair, the read completes the
    condition on its own, so the read's door (``watch
    reconcile-course``) is the trigger — no settle path
    fires it, because no delivery carries the
    speciation. A head the reconciler produced is
    excluded: its red flags as red-on-reconciled beside
    the verdict, and the act never answers its own
    product. Dedup is per (repo, pr, head, condition):
    a re-read at the same head fires nothing; a new
    head is a new condition and is speciated afresh.
    The event names each failing check and the species
    its lines carried — surface and trigger only: the
    cure is the reconcile act's in its course form,
    never the watcher's."""
    repo, pr = entry["repo"], int(entry["pr"])
    if not sha:
        return []
    if f"{repo}|{pr}|{sha}|red" not in state["fired"]:
        return []
    failing = stale_course_for(state, repo, pr, sha)
    if not failing:
        return []
    if sha in reconciled_shas(state, repo, pr):
        return []
    key = f"{repo}|{pr}|{sha}|{STALE_COURSE}"
    if key in state["fired"]:
        return []
    state["fired"].append(key)
    return [
        {
            "kind": EVENT_KIND,
            "version": EVENT_VERSION,
            "repo": repo,
            "pr": pr,
            "head_sha": sha,
            "verdict": "red",
            "mergeable": mergeable_for(state, repo, pr, sha),
            "transition": STALE_COURSE,
            "title": STALE_COURSE_TITLE,
            "remedy": STALE_COURSE_REMEDY,
            "failing": failing,
            "destination": entry["destination"],
            "source": source,
            "fired_at": _iso(now),
        }
    ]


def _waiting_conflicted_transition(state, entry, sha, source, now, active=None) -> list[dict]:
    """The named transition — "waiting, conflicted: main
    moved" — as its own event record, or nothing (issue
    #1576). It fires when a mergeable read stands
    recorded for a head as ``conflicting``, check
    activity stands for the head, and no verdict stands
    fired for it: the PR is still waiting on its checks,
    so the green-unmergeable pair (which needs the
    green) cannot fire and no settled event wakes the
    holder — until this condition, the state derived
    nothing at all. The judgement stands at the
    watcher's read doors — a mergeable fact delivered
    or read for a head found waiting — never on the
    per-delivery settle path: a head mid-settle is
    spoken for by its verdict alone, and a fact that
    arrives ahead of the head's checks (the recorded
    sequences' own order) fires nothing until a read
    finds the head waiting. The activity requirement is
    the waiting itself: a head with no check activity
    standing is not yet waiting (its checks may have
    settled outside the watcher's record, where the
    verdict family speaks when its read arrives).
    ``active`` is the caller's word for activity the
    state cannot see — the reconcile read's own runs;
    None derives it from the state's recorded runs and
    suites. No verdict is required and none is implied,
    and once a verdict fires for the head the verdict
    family owns it (a green landing while the head
    still stands conflicting fires green-unmergeable as
    it always has). Dedup is per (repo, pr, head,
    condition): a re-read at the same head fires
    nothing; a new head is a new condition. The
    transition is the reconciler's trigger (``watch
    reconcile-act``) in its waiting form: the routine
    mechanical case is repaired by the system, and a
    conflict that is not mechanical flags to the holder
    through the act."""
    repo, pr = entry["repo"], int(entry["pr"])
    if not sha:
        return []
    if mergeable_for(state, repo, pr, sha) != "conflicting":
        return []
    if active is None:
        active = any(
            fact.get("repo") == repo and fact.get("sha") == sha
            for fact in list(state["runs"].values()) + list(state["suites"].values())
        )
    if not active:
        return []
    if f"{repo}|{pr}|{sha}|green" in state["fired"]:
        return []
    if f"{repo}|{pr}|{sha}|red" in state["fired"]:
        return []
    key = f"{repo}|{pr}|{sha}|{WAITING_CONFLICTED}"
    if key in state["fired"]:
        return []
    state["fired"].append(key)
    return [
        {
            "kind": EVENT_KIND,
            "version": EVENT_VERSION,
            "repo": repo,
            "pr": pr,
            "head_sha": sha,
            "verdict": "",
            "mergeable": "conflicting",
            "transition": WAITING_CONFLICTED,
            "title": WAITING_CONFLICTED_TITLE,
            "remedy": WAITING_CONFLICTED_REMEDY,
            "destination": entry["destination"],
            "source": source,
            "fired_at": _iso(now),
        }
    ]


def note_reconciled(state: dict, repo: str, pr: int, sha: str) -> None:
    """Record a head the reconciler produced for a PR,
    so a red settle on that head is judged as what it
    is — checks red on the reconciled tree, a valid
    issue — and not as an ordinary red."""
    if not sha:
        return
    rows = state.setdefault("reconciled", [])
    row = {"repo": repo, "pr": int(pr), "sha": sha}
    if row not in rows:
        rows.append(row)


def reconciled_shas(state: dict, repo: str, pr: int) -> set[str]:
    return {
        row["sha"]
        for row in state.get("reconciled", [])
        if row["repo"] == repo and int(row["pr"]) == int(pr)
    }


def note_reconcile_failure(state: dict, repo: str, pr: int, flag: str, now=None) -> int:
    """Count one failed reconciliation for a PR and
    return the standing count. The count is what the
    repeated-failure flag reads."""
    key = f"{repo}|{pr}"
    rows = state.setdefault("reconcile_failures", {})
    row = rows.get(key) or {"count": 0, "last_flag": "", "last_at": ""}
    row["count"] += 1
    row["last_flag"] = flag
    row["last_at"] = _iso(now)
    rows[key] = row
    return row["count"]


def reconcile_failure_count(state: dict, repo: str, pr: int) -> int:
    row = (state.get("reconcile_failures") or {}).get(f"{repo}|{pr}")
    return int(row["count"]) if row else 0


def flag_event(state, entry, sha, flag, issue, source, now) -> dict | None:
    """A flag record — the watcher's one escalation
    shape, fired only for a valid issue. The record
    names the issue in plain words, never the state
    alone; a beyond-growth record also carries its
    clearing act as its remedy. Dedup is per (repo,
    pr, head, flag class): the same issue on the same
    head flags once; a new head carrying the same
    issue flags again."""
    repo, pr = entry["repo"], int(entry["pr"])
    key = f"{repo}|{pr}|{sha}|flag:{flag}"
    if key in state["fired"]:
        return None
    state["fired"].append(key)
    record = {
        "kind": EVENT_KIND,
        "version": EVENT_VERSION,
        "repo": repo,
        "pr": pr,
        "head_sha": sha,
        "verdict": "",
        "mergeable": mergeable_for(state, repo, pr, sha),
        "transition": FLAG_TRANSITION,
        "flag": flag,
        "issue": issue,
        "destination": entry["destination"],
        "source": source,
        "fired_at": _iso(now),
    }
    if flag == FLAG_BASELINE_BEYOND_GROWTH:
        # The record names its own clearing act: what a
        # desk does to clear this flag stands on the
        # record, not in the doctrine docs alone.
        record["remedy"] = BEYOND_GROWTH_REMEDY
    return record


def _red_on_reconciled(state, entry, sha, verdict, source, now) -> list[dict]:
    """Checks settling red on a head the reconciler
    produced flag as a valid issue beside the red
    event: the reconciliation's own tree failed, which
    no further automatic merge-in answers."""
    if verdict["verdict"] != "red":
        return []
    if sha not in reconciled_shas(state, entry["repo"], int(entry["pr"])):
        return []
    names = [
        fact.get("name", "") if isinstance(fact, dict) else str(fact)
        for fact in verdict["failing"]
    ]
    failing = ", ".join(name for name in names if name) or "unnamed checks"
    flag = flag_event(
        state, entry, sha, FLAG_RED_ON_RECONCILED,
        f"checks red on the reconciled tree: {failing}",
        source, now,
    )
    return [flag] if flag is not None else []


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
        mergeable = mergeable_for(state, repo, int(entry["pr"]), sha)
        event = _event(state, entry, sha, verdict, len(runs), source, now, mergeable)
        if event is not None:
            events.append(event)
            events.extend(_red_on_reconciled(state, entry, sha, verdict, source, now))
        events.extend(_unmergeable_transition(state, entry, sha, source, now))
        events.extend(_generated_stale_transition(state, entry, sha, verdict, source, now))
    return events


def apply_event(state: dict, event_type: str, payload: dict, now: datetime | None = None) -> list[dict]:
    """Fold one webhook delivery (``check_run`` or
    ``check_suite``) into the state and return the events
    it settles (usually none). A ``pull_request`` delivery
    settles nothing itself: it carries the PR's mergeable
    fact, which is noted against its head sha — and when
    that fact completes the green-but-conflicting pair
    for a head whose green already fired, the delivery
    fires the named transition; a conflicting fact for a
    head no verdict stands fired for fires the
    waiting-conflicted transition instead (issue #1576).
    Other types change nothing."""
    repo = ((payload.get("repository") or {}).get("full_name")) or ""
    if not repo:
        return []
    if event_type == "pull_request":
        pr_obj = payload.get("pull_request") or {}
        number = pr_obj.get("number")
        if number is None:
            return []
        sha = ((pr_obj.get("head") or {}).get("sha")) or ""
        note_mergeable(state, repo, int(number), mergeable_from_pr(pr_obj), sha)
        entry = find_registration(state, repo, int(number))
        if entry is None:
            return []
        events = _unmergeable_transition(state, entry, sha, "webhook", now)
        events.extend(_waiting_conflicted_transition(state, entry, sha, "webhook", now))
        return events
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


def apply_check_runs(
    state: dict,
    repo: str,
    pr: int,
    payload: dict,
    now: datetime | None = None,
    pr_read: dict | None = None,
    base_fact: dict | None = None,
) -> list[dict]:
    """The reconciler's door into the same verdict: one
    ``get_check_runs`` read for one registered PR (the
    fallback for a missed delivery). Runs group by head
    sha, each group judged by ``verdict_for_runs``; a
    settled group fires unless the webhook already fired
    that verdict for that sha. ``pr_read`` — the saved
    pull-request read for the same PR, when the desk
    saved one — notes its mergeable fact before the
    groups judge, so the condition rides this path
    exactly as it rides the webhook path. A run
    carrying no head sha of its own — the connector's
    reduced read is that shape — groups under the PR
    read's head sha when one stands beside the read:
    the restoration lives here, in the machinery, not
    in each consumer of the fallback path. Runs with
    a sha keep their own grouping untouched, and a
    read with neither run shas nor a PR read settles
    nothing, as before. ``base_fact`` — the saved base
    fact for the same PR (``{head_sha, base_head,
    merge_base}``, the host's compare read in the
    watcher's own shape), when the caller saved one —
    is noted before the groups judge, so the
    generated-staleness condition can complete on this
    path; no fact stands on the webhook path, where the
    condition therefore never fires. The PR read's
    mergeable fact also completes the waiting-conflicted
    condition (issue #1576) for its own head, judged
    after the groups whether they settled or not."""
    entry = find_registration(state, repo, pr)
    if entry is None:
        return []
    beside_sha = ""
    if isinstance(pr_read, dict):
        pr_obj = pr_read.get("pull_request")
        if not isinstance(pr_obj, dict):
            pr_obj = pr_read
        fact_sha = ((pr_obj.get("head") or {}).get("sha")) or ""
        beside_sha = fact_sha
        note_mergeable(state, repo, pr, mergeable_from_pr(pr_obj), fact_sha)
    if isinstance(base_fact, dict):
        # The base fact (issue #1846): the compare read's
        # answer for one head, noted before the groups
        # judge so the generated-staleness condition
        # rides this path exactly as the mergeable fact
        # does. Its own head sha keys it; a fact carrying
        # none keys nothing and is not noted.
        fact_head = base_fact.get("head_sha") or beside_sha
        if fact_head:
            note_base_fact(
                state, repo, pr, fact_head,
                base_fact.get("base_head") or "",
                base_fact.get("merge_base") or "",
            )
    groups: dict[str, list[dict]] = {}
    for run in payload.get("check_runs") or []:
        fact = {k: run.get(k) or "" for k in ("name", "status")}
        fact["conclusion"] = run.get("conclusion")
        groups.setdefault(run.get("head_sha") or beside_sha, []).append(fact)
    events = []
    for sha, runs in groups.items():
        if not sha:
            continue
        verdict = verdict_for_runs(runs)
        if not verdict["settled"]:
            continue
        event = _event(
            state, entry, sha, verdict, len(runs), "reconcile", now,
            mergeable_for(state, repo, pr, sha),
        )
        if event is not None:
            events.append(event)
            events.extend(_red_on_reconciled(state, entry, sha, verdict, "reconcile", now))
        events.extend(_unmergeable_transition(state, entry, sha, "reconcile", now))
        events.extend(_generated_stale_transition(state, entry, sha, verdict, "reconcile", now))
    if beside_sha:
        # The waiting-conflicted condition (issue #1576)
        # judges the PR read's own head after the groups,
        # settled or not: a head whose checks never
        # settled is exactly the head the loop above
        # cannot speak for, and its mergeable fact stands
        # noted from the same read. The read's own runs
        # for the head are its standing check activity. A
        # head a group just settled is excluded by the
        # condition itself — its verdict stands fired.
        events.extend(_waiting_conflicted_transition(
            state, entry, beside_sha, "reconcile", now,
            active=bool(groups.get(beside_sha)),
        ))
    return events
