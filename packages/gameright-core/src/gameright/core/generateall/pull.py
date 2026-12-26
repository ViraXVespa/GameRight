from __future__ import annotations
from pathlib import Path
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from .all import REMOTE, _current_branch, _default_ref, _is_ancestor, _merge_in_progress, _pull_not_asked, _pull_refusal


def _pull(
    root: Path, *, merge: bool = False
) -> tuple[list[str], str, Found | None]:
    """The pull leg: (report lines, the baselines derivation's
    claims ref, a refusal or None).

    The claims ref names the incoming side the landing
    derivation judges the pulled tree against: the pulled
    ref itself when this leg merged it in (the commit
    MERGE_HEAD named during the merge), HEAD when the branch
    already stood current (the baselines render's standing
    form). A tree whose remote names no default branch pulls
    nothing: the leg stands down by name in the report and
    the remake proceeds over the standing tree. A pull that
    would move the branch — a merge into a seat branch, a
    fast-forward of the default branch itself — runs only
    when `merge` asks for it (issue #1676); unasked, the leg
    refuses with `_pull_not_asked` after the fetch."""
    if _merge_in_progress(root):
        return [], "", Found(
            lines=[
                "A merge already stands in progress in this "
                "tree, so the pull does not start: that state "
                "belongs to the commit and the merge resolver, "
                "not this call. Finish the merge (or abort "
                "it), then run the act again. Nothing was "
                "rendered."
            ],
            status="FAIL",
            fields={"error": "merge-in-progress"},
        )
    branch = _current_branch(root)
    if not branch:
        return [], "", Found(
            lines=[
                "This tree stands on a detached head, so "
                "there is no branch for the pull to merge "
                "into. Name the branch the PR will stand on "
                "(`git switch <branch>`), or run with "
                "--no-pull to remake over the standing tree. "
                "Nothing was rendered."
            ],
            status="FAIL",
            fields={"error": "detached-head"},
        )
    code, _out, _err = _git(root, "fetch", REMOTE, timeout=300)
    ref, default_branch = _default_ref(root)
    if code != 0 or not ref:
        return [
            f"The pull stood down: no default branch could "
            f"be read from {REMOTE}, so nothing was pulled "
            "and the remake judges the standing tree."
        ], "HEAD", None
    if branch == default_branch:
        if _is_ancestor(root, ref, "HEAD"):
            if _is_ancestor(root, "HEAD", ref):
                return [
                    f"Pull: the tree stands on {default_branch} "
                    f"itself, already current with {ref}; "
                    "nothing to pull."
                ], "HEAD", None
            return [
                f"Pull: the tree stands on {default_branch} "
                f"itself, ahead of {ref} by its own commits; "
                "there is nothing for a pull to bring in, and "
                "the remake judges the standing tree."
            ], "HEAD", None
        if _is_ancestor(root, "HEAD", ref):
            if not merge:
                return [], "", _pull_not_asked(
                    root, ref, branch, fast_forward=True
                )
            code, _out, err = _git(
                root, "merge", "--ff-only", ref, timeout=300
            )
            if code != 0:
                return [], "", _pull_refusal(root, ref, err)
            return [
                f"Pull: --merge was asked, and the merge is "
                f"the act's first act — {default_branch} "
                f"fast-forwarded to {ref} before anything "
                "was rendered."
            ], "HEAD", None
        return [], "", Found(
            lines=[
                f"The tree stands on {default_branch} itself, "
                f"and it has diverged from {ref}: neither "
                "contains the other, so no fast-forward "
                "stands. A seat branch is where a pull "
                "composes — switch to one, or settle the "
                "default branch's divergence by its own "
                "acts. Nothing was rendered."
            ],
            status="FAIL",
            fields={"error": "default-branch-diverged", "pull_ref": ref},
        )
    if _is_ancestor(root, ref, "HEAD"):
        return [
            f"Pull: {ref} already stands in {branch}; the "
            "branch is current with the default branch."
        ], "HEAD", None
    if not merge:
        return [], "", _pull_not_asked(
            root, ref, branch, fast_forward=False
        )
    code, _out, err = _git(root, "merge", "--no-edit", ref, timeout=300)
    if code != 0:
        return [], "", _pull_refusal(root, ref, err)
    return [
        f"Pull: --merge was asked, and the merge is the "
        f"act's first act — {ref} merged into {branch} "
        "before anything was rendered."
    ], ref, None


def _tracked_paths(root: Path) -> set[str]:
    """Every path the index tracks — the staging filter's
    second arm (a render that deletes a tracked output has
    no file left to test)."""
    code, out, _err = _git(root, "ls-files", "-z")
    if code != 0:
        return set()
    return {token for token in out.split("\0") if token}
