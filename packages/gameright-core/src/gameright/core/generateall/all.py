from __future__ import annotations
from pathlib import Path
from .. import cisetup, generategate, mergeregen
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from ..mergeregen import surface_generated


__all__ = [
    "generate",
    "generate_all_run",
]


REMOTE = "origin"


def _merge_in_progress(root: Path) -> bool:
    """Whether a merge stands in progress in this tree."""
    code, out, _err = _git(root, "rev-parse", "--verify", "--quiet", "MERGE_HEAD")
    return code == 0 and bool(out.strip())


def _current_branch(root: Path) -> str:
    """The branch the tree stands on, or "" on a detached head."""
    code, out, _err = _git(root, "symbolic-ref", "--short", "-q", "HEAD")
    return out.strip() if code == 0 else ""


def _default_ref(root: Path) -> tuple[str, str]:
    """(the remote's default branch ref, its branch name) —
    ("", "") when no remote default can be read: the remote
    names its own head (origin/HEAD), and origin/main stands
    as the fallback reading."""
    code, out, _err = _git(
        root, "symbolic-ref", "--short", "-q", f"refs/remotes/{REMOTE}/HEAD"
    )
    if code == 0 and out.strip():
        ref = out.strip()
        return ref, ref.split("/", 1)[1] if "/" in ref else ref
    code, _out, _err = _git(
        root, "rev-parse", "--verify", "--quiet", f"{REMOTE}/main"
    )
    if code == 0:
        return f"{REMOTE}/main", "main"
    return "", ""


def _is_ancestor(root: Path, ref: str, of: str) -> bool:
    """Whether `ref` is an ancestor of `of` (fully contained)."""
    code, _out, _err = _git(root, "merge-base", "--is-ancestor", ref, of)
    return code == 0


def _conflicted_paths(root: Path) -> list[str]:
    """The paths a stopped merge leaves conflicted."""
    code, out, _err = _git(root, "diff", "--name-only", "--diff-filter=U")
    if code != 0:
        return []
    return sorted(line for line in out.splitlines() if line.strip())


def _pull_refusal(root: Path, ref: str, err: str) -> Found:
    """The refusal for a pull whose merge stopped: the
    branch-rendered conflicts name the merge resolver, the
    publish-rendered conflicts name the stale-instance form
    (their outputs stand unversioned, so a standing copy is
    removed, not taken a side of — the publish re-renders
    them, GR #2027), the rest are a person's, the merge
    stands exactly as it stopped, and nothing was rendered
    over it."""
    conflicts = _conflicted_paths(root)
    declared, problems = surface_generated(root)
    generated: list[str] = []
    publish_rendered: list[str] = []
    if not problems:
        for path in conflicts:
            key = mergeregen.surface_for_path(declared, path)
            if key is None:
                continue
            if declared[key].placement == "publish":
                publish_rendered.append(path)
            else:
                generated.append(path)
    hands = [
        path
        for path in conflicts
        if path not in generated and path not in publish_rendered
    ]
    lines = [
        f"The pull of {ref} stopped on conflicts, so nothing "
        "was rendered: a remake over a half-merged tree would "
        "bake the conflict into the generated files. The "
        "merge stands exactly as it stopped."
    ]
    if generated:
        lines.append(
            "These conflicted files are generated surfaces' "
            "own — the merge resolver regenerates them from "
            "the merged tree: `gameright setup merge-driver`."
        )
        lines += [f"  generated: {path}" for path in generated]
    if publish_rendered:
        lines.append(
            "These conflicted files belong to surfaces that "
            "render at the Pages publish (GR #2027) and stand "
            "unversioned, so the copies standing here are "
            "stale instances: remove them rather than taking "
            "a side — the publish renders the surfaces from "
            "the landed tree, and `gameright setup "
            "merge-render` renders them on demand."
        )
        lines += [f"  publish-rendered: {path}" for path in publish_rendered]
    if hands:
        lines.append(
            "These conflicted files are a person's to resolve "
            "by hand:"
        )
        lines += [f"  conflicted: {path}" for path in hands]
    if not conflicts:
        tail = [line for line in err.splitlines() if line.strip()]
        lines = [
            f"The pull of {ref} did not complete, so nothing "
            "was rendered. git's answer ended:"
        ]
        lines += [f"  {line}" for line in tail[-5:]]
    lines.append(
        "Finish the merge (or abort it), then run the act "
        "again — over a composed tree it renders everything "
        "and changes nothing."
    )
    return Found(
        lines=lines,
        status="FAIL",
        fields={
            "error": "pull-stopped",
            "pull_ref": ref,
            "conflicted": ",".join(conflicts),
        },
    )


def _pull_not_asked(
    root: Path, ref: str, branch: str, *, fast_forward: bool
) -> Found:
    """The refusal for a pull that would move the branch
    when no merge was asked (issue #1676): the act fetched
    and judged, and stops there — a regeneration command
    does not merge into a branch unasked, in whatever tree
    it was invoked in. The refusal names the move it did
    not make and both ways forward: the merge by hand, or
    the act asked to perform it with `--merge`, where it
    stands as the report's headline."""
    move = (
        f"fast-forward {branch} to {ref}"
        if fast_forward
        else f"merge {ref} into {branch}"
    )
    return Found(
        lines=[
            f"The pull fetched {ref}, and {branch} does not "
            f"stand current with it: composing this tree "
            f"would {move}. The act did not — a regeneration "
            "does not move a branch unasked, in whatever "
            "tree it is invoked in (issue #1676: two review "
            "trees standing on another author's branches "
            "were merged under their seats by this leg's "
            "default, and each composition was cured by "
            "hand). Nothing was rendered.",
            "The ways forward: make the merge yourself "
            f"(`git merge --no-edit {ref}`) and run the act "
            "again — over a current branch it proceeds — or "
            "run the act with --merge, and the act performs "
            "the merge as its headline act, announced first, "
            "before any rendering.",
        ],
        status="FAIL",
        fields={
            "error": "pull-not-asked",
            "pull_ref": ref,
            "branch": branch,
        },
    )
