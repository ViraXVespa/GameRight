from __future__ import annotations
import json
from dataclasses import dataclass, field
from ..envelope import Event, make_event
from .. import mergeregen as _mergeregen


#: The outcome event types: one per fire, under the
#: fire's key, so the journal itself is the idempotence
#: record (see the module head).
RENDERED = "regen.rendered"


CURRENT = "regen.current"


FAILED = "regen.failed"


OUTCOME_TYPES = (RENDERED, CURRENT, FAILED)


INGRESS = "merge-render"


#: The commit the act authors, in its standing form: the
#: subject names the act and the merge it answers; the
#: body carries the merge commit and the remade surfaces,
#: so the branch's history reads as the journal does.
COMMIT_SUBJECT = "render: regenerate the generated surfaces over {repo}#{pr}'s merge"


def fire_key(repo: str, pr: int) -> str:
    """A fire's identity: one merge, one outcome. A PR
    merges once, so (repo, pr) names the fire whole; the
    merge commit the fire judged stands in the outcome's
    own record."""
    return f"regen:{repo}:pr:{pr}"


@dataclass(frozen=True)
class RegenTarget:
    """One repo the trigger watches: the branches whose
    merges fire the act, the managed checkout the act
    renders in, the remote it reads and pushes, and the
    render identity it commits under where the record
    declares one."""

    repo: str
    branches: tuple = ("main",)
    checkout: str = ""
    remote: str = ""
    identity_name: str = ""
    identity_email: str = ""


def parse_targets(record: object) -> dict[str, RegenTarget]:
    """The targets record (JSON's shape: repo -> its
    target), read strictly: a record that does not parse
    is refused in plain words, never guessed into a
    smaller watch than it declares."""
    if not isinstance(record, dict) or not record:
        raise ValueError(
            "the regen targets record names no repo — it is a "
            "map of repo -> {branches, checkout, remote, "
            "identity}, and an empty watch is a refusal, not "
            "a quiet run")
    targets: dict[str, RegenTarget] = {}
    for repo, spec in record.items():
        if not isinstance(repo, str) or "/" not in repo:
            raise ValueError(
                f"the regen targets record names {repo!r} — a "
                "repo is owner/name, the board's own form")
        if not isinstance(spec, dict):
            raise ValueError(
                f"the regen target for {repo} is not a record — "
                "name its branches, its checkout, and its "
                "remote as a map")
        branches = spec.get("branches") or ["main"]
        if not isinstance(branches, list) or not all(
                isinstance(b, str) and b for b in branches):
            raise ValueError(
                f"the regen target for {repo} names branches "
                f"{branches!r} — a list of branch names, the "
                "configured target branches merges fire on")
        checkout = str(spec.get("checkout") or "")
        if not checkout:
            raise ValueError(
                f"the regen target for {repo} names no "
                "checkout — the act renders in a managed "
                "checkout of its own, never a seat's tree, so "
                "the target declares the tree's path")
        targets[repo] = RegenTarget(
            repo=repo,
            branches=tuple(branches),
            checkout=checkout,
            remote=str(spec.get("remote") or
                       f"https://github.com/{repo}.git"),
            identity_name=str(spec.get("identity_name") or ""),
            identity_email=str(spec.get("identity_email") or ""),
        )
    return targets


@dataclass(frozen=True)
class MergeFire:
    """One merge standing due: its journal position, its
    repo and PR, and the merge event's own time."""

    seq: int
    repo: str
    pr: int
    occurred_at: float


def plan_fires(events, targets: dict[str, RegenTarget]):
    """Judge a window of journal events (``(seq, event)``
    pairs in order): the fires standing due and the
    outcomes already standing. Pure: the same window
    always yields the same plan. An outcome found in the
    window discharges its fire wherever the two stand —
    the act appends the outcome after the merge it
    answers, so one forward pass over the window is the
    whole derivation, and a cursor lost behind an outcome
    re-derives the stand-down from the record itself."""
    outcomes: dict[str, Event] = {}
    merges: list[MergeFire] = []
    for seq, event in events:
        if event.type in OUTCOME_TYPES:
            outcomes[event.source_key] = event
        elif event.type == "pr.merged" and event.repo in targets:
            number = int(event.refs.get("pr", 0) or 0)
            if number:
                merges.append(MergeFire(
                    seq=seq, repo=event.repo, pr=number,
                    occurred_at=event.occurred_at))
    fires = [fire for fire in merges
             if fire_key(fire.repo, fire.pr) not in outcomes]
    return fires, outcomes


@dataclass(frozen=True)
class PrFact:
    """A merged PR's live record, in the fields the fire
    judges: whether it stands merged, the branch it
    merged into, and the merge commit the freeze fixed."""

    merged: bool
    base: str = ""
    merge_sha: str = ""
    merged_at: float = 0.0


def _gh_runner(argv: list[str]) -> str:
    # Through the one access boundary (ghaccess.run_gh,
    # GR #1586): read_pr_fact catches broadly, so the
    # refusal reads as the unreadable primary it already
    # names at the fire — the form absorbs it unchanged.
    return _mergeregen.run_gh(argv)


def read_pr_fact(repo: str, number: int, *,
                 runner=_gh_runner) -> PrFact | None:
    """One PR's live read through the gh CLI (the adapter's
    own transport): the REST record's merged flag, base
    ref, and merge commit. A read that cannot be taken
    returns None — an unreadable primary is a named
    failure at the fire, never a guessed fact."""
    from ..githubadapter import parse_ts

    try:
        payload = json.loads(runner(
            ["gh", "api", f"repos/{repo}/pulls/{number}"]))
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    merged_at = payload.get("merged_at")
    return PrFact(
        merged=bool(payload.get("merged")),
        base=str((payload.get("base") or {}).get("ref") or ""),
        merge_sha=str(payload.get("merge_commit_sha") or ""),
        merged_at=parse_ts(merged_at) if merged_at else 0.0,
    )
