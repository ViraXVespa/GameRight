from __future__ import annotations
from .mergeable import _iso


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
