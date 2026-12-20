"""Merge-event regeneration (GR #1591, the direction's
fifth leg): the chain's own merge event fires the standing
render act, so no seat pays a manual merge-up for a shared
generated surface again.

The direction's words: "programmatic signal events that
regenerate the generative files whenever a PR merges into
main (or configured target branch[es])". The specimen
stands on the issue's face: Grok Build's two lane PRs both
re-derived the same baselines over the same main; the
second to land left the first's branch stale on the shared
generated file, and a tending seat paid a manual merge-up
plus re-derivation — the exact cure this leg exists to
make unnecessary, paid by hand for every sibling PR until
the leg lands.

What stands already, and what this module is not:

- **The render act stands** — gameright-core's
  ``generate_all_run`` (``gameright setup generate``'s
  remake half): every surface the merge driver declares,
  rendered over a tree through the one render dispatch,
  each render run twice and required to settle, what the
  renders changed staged in the index. Seats fire it by
  hand before a PR opens and again at landing merge-ups.
  This module duplicates none of it; it reaches it.
- **The freeze stands** — the merge itself, per GR #1403's
  design record (``design/freeze-pull-generate.md``): a
  merge to the target branch fixes the source tree the
  render judges. The record's own build named a workflow
  on the push as the trigger; the direction's extension
  re-homes the trigger in the chain, and the journal form
  is the safer one: a render commit is a push but not a
  merge, so a trigger keyed on the merge event cannot
  loop on its own output, where the push form needed its
  path exclusions to say the same thing.

What this module is: the trigger and its record.

- **The derivation is the journal's own.** A run reads the
  journal forward from its cursor for ``pr.merged`` events
  on configured repos. Each merge resolves live before any
  act (§3.7's discipline, the board router's own form):
  the PR's record names its base branch and its merge
  commit, and the fire judges those, never the event's
  summary prose. A merge into a branch the target does not
  configure is not this trigger's fire — it is named in
  the run's report and earns no event.
- **The act is the standing act, fired on a managed
  checkout.** Each target names its own checkout — the
  trigger's tree, never a seat's. The act positions it at
  the target branch's current head — the merged tree as
  it stands, the merge commit inside it (a head that has
  advanced past the merge has subsumed it, and its own
  fire will read the render this one leaves; positioning
  back at the merge commit would re-render a tree the
  branch has already moved past and strand the render
  commit behind the head it must land on). The outcome
  records both the merge commit and the head judged, so
  the two are never confused. The act runs the remake
  with no pull (the positioning is the pull), and commits
  what the renders changed to the target branch and
  pushes. The render identity is declared, never invented:
  the target's record names it, or the checkout's own git
  configuration carries it; where neither stands the act
  refuses in plain words rather than authoring a commit
  under a name nobody declared.
- **Every fire earns exactly one outcome event**, keyed
  ``regen:<repo>:pr:<n>``: ``regen.rendered`` (the act
  regenerated and committed; the render commit and the
  remade surfaces stand in its record), ``regen.current``
  (the read fired and the merged tree already stood
  current — the stand-down, journal-visible as its own
  fact, not an absence), or ``regen.failed`` (the act
  could not complete: the live read unreadable, the PR
  standing unmerged under its own merge event, the
  checkout dirty or unpositionable, the render refused,
  the commit or the push refused — the failure's plain
  words stand in the event, because this house has buried
  enough silent legs). A failed fire lags the surfaces,
  never breaks the sources (the design record's guard):
  the merged tree stands regardless, the failure stands
  in the journal where it is seen, and the next merge's
  fire re-derives the whole tree, the hand cure
  (``gameright setup generate`` in the checkout) standing
  beside it.
- **Idempotence is derived, not remembered.** An outcome
  stands in the journal under its fire's key; a run that
  re-reads a merge (its cursor written after the outcome,
  or lost) finds the outcome in its own window and stands
  the fire down. The cursor is a reading bound, never the
  record of what fired.
- **The run's health receipts like every other unit's**:
  one ``trigger.fired`` per applied run under the
  ``merge-render`` key, delivered when outcomes stand,
  quiet when no fire did.

The run's form is the chain's one-shot form (the figure
reconciliation pass's shape): a report run fires nothing
and appends nothing — it names the fires standing due;
under ``--apply`` the acts run and the outcomes append.
The deployment's cycle is what calls it standing; that
wiring, the targets record's live contents, and the
render identity's push standing under branch protection
are the deployment act, named in the landing record.
"""

from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from gameright.core.found import Found

from .ghaccess import run_gh
from .envelope import Event, make_event

#: The outcome event types: one per fire, under the
#: fire's key, so the journal itself is the idempotence
#: record (see the module head).
RENDERED = "regen.rendered"
CURRENT = "regen.current"
FAILED = "regen.failed"
OUTCOME_TYPES = (RENDERED, CURRENT, FAILED)

TRIGGER = "merge-render"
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


# ------------------------------------------------------------------
# The targets record
# ------------------------------------------------------------------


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


# ------------------------------------------------------------------
# The derivation: fires from the journal's own record
# ------------------------------------------------------------------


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


# ------------------------------------------------------------------
# The live resolution: the merge's own record, read fresh
# ------------------------------------------------------------------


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
    # Through the GitHub access token component (GR #1586,
    # ghaccess.py): an access failure raises its named
    # refusal, which read_pr_fact's broad catch reads as the
    # unreadable primary it already names at the fire.
    return run_gh(argv)


def read_pr_fact(repo: str, number: int, *,
                 runner=_gh_runner) -> PrFact | None:
    """One PR's live read through the gh CLI (the adapter's
    own transport): the REST record's merged flag, base
    ref, and merge commit. A read that cannot be taken
    returns None — an unreadable primary is a named
    failure at the fire, never a guessed fact."""
    from .githubadapter import parse_ts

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


# ------------------------------------------------------------------
# The act: the standing render, fired on the managed checkout
# ------------------------------------------------------------------


@dataclass
class RegenOutcome:
    """One fire's outcome, before it is journaled: its
    kind (one of OUTCOME_TYPES), the reading in words, and
    the facts its event carries."""

    kind: str
    detail: str
    branch: str = ""
    merge_sha: str = ""
    render_sha: str = ""
    positioned: str = ""
    surfaces: tuple = ()
    files: tuple = ()


def _git(runner, root: Path, *args: str):
    return runner(["git", "-C", str(root), *args])


def _subprocess_git(argv: list[str]):
    proc = subprocess.run(argv, capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def _default_render(root: Path) -> Found:
    """The standing act itself (gameright-core's
    ``generate_all_run``), reached, not duplicated: the
    remake over the standing tree, no pull — the trigger's
    positioning is the pull, and the act's own pull leg
    merges the default branch into a seat's branch, a
    shape a managed checkout standing on the target
    branch does not take."""
    from gameright.core.generateall import generate_all_run

    return generate_all_run(root, pull=False)


def actuate(target: RegenTarget, fire: MergeFire, fact: PrFact, *,
            render=_default_render, git=_subprocess_git) -> RegenOutcome:
    """Fire the act for one merge: position the managed
    checkout at the freeze, run the standing remake,
    commit and push what it changed. Every refusal is an
    outcome in plain words; this function raises only on
    the act's own defects, which the run names as one."""
    repo, branch = target.repo, fact.base
    root = Path(target.checkout).expanduser()
    base = {"branch": branch, "merge_sha": fact.merge_sha}

    def failed(detail: str, **extra) -> RegenOutcome:
        return RegenOutcome(FAILED, detail, **{**base, **extra})

    # The checkout: the trigger's own tree. Absent, it is
    # cloned from the target's remote; standing but not a
    # git tree, it is a person's, and the act refuses
    # rather than clearing a tree it does not own.
    if not root.exists():
        root.parent.mkdir(parents=True, exist_ok=True)
        code, _out, err = git(["git", "clone", target.remote, str(root)])
        if code != 0:
            tail = [ln for ln in err.splitlines() if ln.strip()]
            return failed(
                "the managed checkout could not be cloned from "
                f"{target.remote}: {tail[-1] if tail else 'git refused'}")
    else:
        code, _out, _err = _git(git, root, "rev-parse", "--git-dir")
        if code != 0:
            return failed(
                f"the managed checkout path {root} stands but is "
                "not a git tree — the act renders in its own "
                "tree and clears no one else's; move it or name "
                "another checkout in the target")

    # Position at the freeze: fetch the branch, then stand
    # the tree on its current head — the merged tree as it
    # stands, this merge inside it (the module head states
    # why the head, never back at the merge commit). A
    # merge commit the branch's head does not contain is
    # a record the act cannot judge: the event and the
    # board disagree about the branch, and that is a
    # failure to name, not a tree to invent.
    code, _out, err = _git(git, root, "fetch", "origin", branch)
    if code != 0:
        tail = [ln for ln in err.splitlines() if ln.strip()]
        return failed(
            f"the fetch of origin/{branch} failed: "
            f"{tail[-1] if tail else 'git refused'}")
    code, head, _err = _git(git, root, "rev-parse",
                            f"origin/{branch}")
    if code != 0 or not head.strip():
        return failed(f"origin/{branch} cannot be read after "
                      "the fetch — the branch's head is unknown")
    head = head.strip()
    positioned = head
    if fact.merge_sha:
        code, _out, _err = _git(
            git, root, "merge-base", "--is-ancestor",
            fact.merge_sha, f"origin/{branch}")
        if code != 0:
            return failed(
                f"the merge commit {fact.merge_sha[:12]} does "
                f"not stand on origin/{branch}'s read head — "
                "the journal's merge and the branch disagree; "
                "the act renders no tree it cannot account "
                "for", positioned=positioned)
    # A dirty managed checkout is a defect to name, never
    # a state to clobber: the act's tree carries only the
    # act's own work, so anything standing in it arrived
    # outside the act.
    code, status, _err = _git(git, root, "status", "--porcelain")
    if code != 0:
        return failed("the managed checkout's state cannot "
                      "be read — git status refused")
    dirty = [ln for ln in status.splitlines() if ln.strip()]
    if dirty:
        return failed(
            "the managed checkout carries changes the act did "
            f"not make ({dirty[0][3:] if len(dirty[0]) > 3 else dirty[0]}"
            + (f", and {len(dirty) - 1} more" if len(dirty) > 1 else "")
            + ") — the act never clobbers its tree; clear it "
              "by hand and the next fire re-derives",
            positioned=positioned)
    code, _out, err = _git(git, root, "checkout", "-B", branch,
                           positioned)
    if code != 0:
        tail = [ln for ln in err.splitlines() if ln.strip()]
        return failed(
            f"the checkout cannot be positioned at {positioned}: "
            f"{tail[-1] if tail else 'git refused'}",
            positioned=positioned)
    # The render identity is declared or it does not
    # stand: the target's record names it, else the
    # checkout's own configuration carries it. An act that
    # committed under an invented name would falsify the
    # commit's provenance, so the absence refuses.
    if target.identity_name and target.identity_email:
        _git(git, root, "config", "user.name", target.identity_name)
        _git(git, root, "config", "user.email", target.identity_email)
    code_n, name, _e = _git(git, root, "config", "user.name")
    code_e, email, _e = _git(git, root, "config", "user.email")
    if code_n != 0 or code_e != 0 or not name.strip() \
            or not email.strip():
        return failed(
            "no render identity stands declared — the target "
            "names none and the checkout's git configuration "
            "carries none; a render commit is authored by a "
            "declared identity or it is not authored",
            positioned=positioned)
    # The act itself: the standing remake over the
    # positioned tree. Its refusals are the fire's failure,
    # in its own words.
    found = render(root)
    if found.status != "PASS":
        tail = [ln for ln in found.lines if ln.strip()]
        return failed(
            "the render refused: "
            + (tail[-1] if tail else "the remake did not stand"),
            positioned=positioned)
    staged = [path for path in
              str(found.fields.get("files", "")).split(",")
              if path]
    remade = tuple(key for key in
                   str(found.fields.get("remade", "")).split(",")
                   if key)
    advanced = (fact.merge_sha and positioned != fact.merge_sha)
    if not staged:
        return RegenOutcome(
            CURRENT,
            "the merged tree's generated surfaces already "
            "stood current — the act rendered and changed "
            "nothing"
            + ("; the branch's head had advanced past the "
               "merge, and the act judged its current tree"
               if advanced else ""),
            branch=branch, merge_sha=fact.merge_sha,
            positioned=positioned, surfaces=remade)
    subject = COMMIT_SUBJECT.format(repo=repo, pr=fire.pr)
    body = (f"Merge: {fact.merge_sha}\n"
            f"Positioned: {positioned}\n"
            f"Surfaces remade: {', '.join(remade) or 'none named'}\n"
            f"Act: gameright signal merge-regen (GR #1591)")
    code, _out, err = _git(git, root, "commit", "-m", subject,
                           "-m", body)
    if code != 0:
        tail = [ln for ln in err.splitlines() if ln.strip()]
        return failed(
            "the render commit did not stand: "
            + (tail[-1] if tail else "git refused"),
            positioned=positioned, surfaces=remade,
            files=tuple(staged))
    code, render_sha, _err = _git(git, root, "rev-parse", "HEAD")
    render_sha = render_sha.strip() if code == 0 else ""
    code, _out, err = _git(git, root, "push", "origin", branch)
    if code != 0:
        tail = [ln for ln in err.splitlines() if ln.strip()]
        return failed(
            "the render commit stands in the managed checkout "
            f"({render_sha[:12]}) but its push to origin/{branch} "
            "did not land: "
            + (tail[-1] if tail else "git refused")
            + " — the next fire re-derives over it, and the "
              "failure stands here until one does",
            positioned=positioned, render_sha=render_sha,
            surfaces=remade, files=tuple(staged))
    return RegenOutcome(
        RENDERED,
        f"the act regenerated {len(staged)} file(s) over the "
        f"merge and committed them to {branch} as "
        f"{render_sha[:12]}"
        + ("; the branch's head had advanced past the merge, "
           "and the act judged its current tree" if advanced
           else ""),
        branch=branch, merge_sha=fact.merge_sha,
        render_sha=render_sha, positioned=positioned,
        surfaces=remade, files=tuple(staged))


# ------------------------------------------------------------------
# The record: one outcome event per fire, the run's receipt
# ------------------------------------------------------------------


def outcome_event(fire: MergeFire, outcome: RegenOutcome,
                  now: float) -> Event:
    """A fire's outcome, in the envelope: derived from the
    journal's merge event and the live record, keyed by
    the fire, carrying the facts the outcome judged —
    branch, merge commit, where the tree was positioned,
    the render commit where one stands, and the reading
    in plain words."""
    record = {
        "repo": fire.repo, "pr": fire.pr,
        "branch": outcome.branch, "merge": outcome.merge_sha,
        "positioned": outcome.positioned,
        "render": outcome.render_sha,
        "surfaces": list(outcome.surfaces),
        "files": list(outcome.files),
        "detail": outcome.detail,
    }
    return make_event(
        outcome.kind,
        occurred_at=now, observed_at=now, provenance="derived",
        source_key=fire_key(fire.repo, fire.pr),
        source_record=record,
        ingress=INGRESS, repo=fire.repo,
        refs={"pr": fire.pr, "branch": outcome.branch,
              "merge": outcome.merge_sha,
              "render": outcome.render_sha},
        summary=(f"{fire.repo}#{fire.pr} merge regeneration: "
                 f"{outcome.detail}"),
    )


def health_event(outcomes: list[RegenOutcome], now: float,
                 due: int) -> Event:
    """The run's own health, in the trigger family's form:
    one receipt per applied run for the merge-render
    trigger — delivered when outcomes stand, quiet when
    no fire did."""
    rendered = sum(1 for o in outcomes if o.kind == RENDERED)
    current = sum(1 for o in outcomes if o.kind == CURRENT)
    failed = sum(1 for o in outcomes if o.kind == FAILED)
    outcome = "delivered" if outcomes else "quiet"
    detail = (f"{due} fire(s) due: {rendered} rendered, "
              f"{current} already current, {failed} failed"
              if outcomes else "no merge fire stood due")
    return make_event(
        "trigger.fired",
        occurred_at=now, observed_at=now, provenance="reported",
        source_key=f"trigger:{TRIGGER}:{int(now // 60)}",
        source_record={"trigger": TRIGGER, "outcome": outcome,
                       "detail": detail},
        ingress=INGRESS,
        refs={"trigger": TRIGGER, "outcome": outcome,
              "detail": detail},
        summary=f"Merge regeneration: {outcome} — {detail}.",
    )


# ------------------------------------------------------------------
# The run: one pass over the journal's new movement
# ------------------------------------------------------------------


@dataclass
class RegenRun:
    """One run's reading: the report lines, the outcome
    events appended (under --apply), the fires that stood
    due, and the cursor the next run reads from."""

    found: Found
    outcomes: list = field(default_factory=list)
    next_state: dict = field(default_factory=dict)


def run_regen(journal, targets: dict[str, RegenTarget],
              state: dict, *, apply: bool,
              now: float | None = None,
              pr_reader=read_pr_fact, render=_default_render,
              git=_subprocess_git, actuate_fn=None) -> RegenRun:
    """One run of the trigger: read the journal forward
    from the state's cursor, derive the fires, and — under
    apply — resolve each live, fire the act on its
    target's managed checkout, and append its outcome.
    A report run fires nothing and advances nothing.

    A torn read refuses the run whole (the staffing
    evaluation's precedent: a read carrying dead letters
    manufactures gaps, so the run names it and derives
    nothing). An applied run's state advances past every
    event it read, its outcomes appended before the state
    is written — a state lost behind its outcomes
    re-derives their stand-downs from the journal itself.
    """
    now = time.time() if now is None else now
    last_seq = int(state.get("last_seq", 0) or 0)
    read = journal.read(from_seq=last_seq + 1, limit=None)
    if read.dead_letters:
        return RegenRun(Found(
            lines=[f"the journal read carries "
                   f"{len(read.dead_letters)} dead letter(s) — "
                   "a torn read refuses the run rather than "
                   "manufacturing a gap in the fires"],
            status="FAIL",
            fields={"ok": False,
                    "dead_letters": len(read.dead_letters)}),
            next_state=dict(state))
    events = list(read.events)
    head_seq = events[-1][0] if events else last_seq
    fires, outcomes = plan_fires(events, targets)
    lines: list[str] = []
    for key in sorted(outcomes):
        lines.append(f"{key}: an outcome already stands "
                     f"({outcomes[key].type}) — the fire "
                     "stands down")
    if not apply:
        for fire in fires:
            lines.append(
                f"{fire_key(fire.repo, fire.pr)}: merge "
                f"standing due (journal seq {fire.seq}) — "
                "a report run fires nothing")
        lines.append(f"merge regeneration: {len(fires)} "
                     f"fire(s) due, {len(outcomes)} already "
                     "standing, cursor at seq "
                     f"{last_seq} (report only)")
        return RegenRun(Found(
            lines=lines, status="PASS",
            fields={"due": len(fires), "standing": len(outcomes),
                    "applied": False, "appended": 0}),
            next_state=dict(state))
    appended: list[RegenOutcome] = []
    for fire in fires:
        target = targets[fire.repo]
        fact = pr_reader(fire.repo, fire.pr)
        if fact is None:
            outcome = RegenOutcome(
                FAILED,
                f"the live read of {fire.repo}#{fire.pr} "
                "could not be taken — the fire is consumed "
                "with its failure standing here, and the "
                "cure is a hand render or the next merge's "
                "fire, which re-derives the whole tree")
        elif not fact.merged:
            outcome = RegenOutcome(
                FAILED,
                f"the journal carries {fire.repo}#{fire.pr} "
                "merged and its live record shows it "
                "unmerged — the reconciler's correction is "
                "that divergence's cure; this fire renders "
                "nothing over a merge that does not stand",
                merge_sha=fact.merge_sha)
        elif fact.base not in target.branches:
            lines.append(
                f"{fire_key(fire.repo, fire.pr)}: merged "
                f"into {fact.base or 'an unnamed branch'} — "
                "not a configured target branch "
                f"({', '.join(target.branches)}); no fire, "
                "no event")
            continue
        else:
            try:
                outcome = (actuate_fn or actuate)(
                    target, fire, fact, render=render, git=git)
            except Exception as exc:  # the act's own defect
                outcome = RegenOutcome(
                    FAILED,
                    f"the act itself failed: {exc} — the "
                    "failure stands here rather than passing "
                    "as a silent skip",
                    branch=fact.base, merge_sha=fact.merge_sha)
        event = outcome_event(fire, outcome, now)
        result = journal.append(event)
        appended.append(outcome)
        lines.append(
            f"{fire_key(fire.repo, fire.pr)}: {outcome.kind} "
            f"— {outcome.detail}"
            + ("" if result.inserted else
               " (the journal already carried this outcome)"))
    receipt = health_event(appended, now, due=len(fires))
    journal.append(receipt)
    lines.append(f"merge regeneration: {len(fires)} fire(s) "
                 f"due, {len(appended)} outcome(s) appended, "
                 f"cursor to seq {head_seq}")
    failed = sum(1 for o in appended if o.kind == FAILED)
    next_state = dict(state)
    next_state["last_seq"] = head_seq
    return RegenRun(Found(
        lines=lines, status="FAIL" if failed else "PASS",
        fields={"due": len(fires), "standing": len(outcomes),
                "applied": True, "appended": len(appended),
                "failed": failed}),
        outcomes=appended, next_state=next_state)
