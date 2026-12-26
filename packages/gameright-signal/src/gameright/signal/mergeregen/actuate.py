from __future__ import annotations
import subprocess
from pathlib import Path
from gameright.core.found import Found
from .targets import COMMIT_SUBJECT, CURRENT, FAILED, MergeFire, PrFact, RENDERED, RegenTarget
from .outcome import RegenOutcome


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
