from __future__ import annotations
import tempfile
from pathlib import Path
from .. import __version__, contract, mergeregen
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from ..mergeregen import GeneratedSurface, _pattern_matches, surface_generated
from .all import EXCLUDED_SURFACES, README_REL
from .outside_paths import _baselines_triggered, _claims_ref, _outside_paths, _touches
from .render_triggered import _render_triggered
from .install_hook import _staged_paths


def commit_render_run(root: Path) -> Found:
    """The pre-commit hook's act: regenerate the surfaces
    this commit touches and stage what the renders change
    into the commit being made.

    Refuses — and the commit does not happen — when the
    surfaces cannot be read, when a triggered surface's
    inputs or outputs carry changes standing outside the
    commit, when a render fails (the baselines derivation's
    refusal of beyond-claim growth among them), or when a
    regeneration does not settle. On success the regenerated
    files stand staged beside the author's own; the hook
    makes no commit of its own.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to regenerate at commit time")
    code, out, _err = _git(root, "rev-parse", "--show-toplevel")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not inside a git working tree, so "
                "there is no commit for the regeneration to "
                "ride. Nothing was rendered."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    top = Path(out.strip())
    declared, problems = surface_generated(top)
    if problems:
        lines = [
            "The tree's generated surfaces could not be read, "
            "so nothing was rendered and the commit does not "
            "stand:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        return Found(
            lines=lines, status="FAIL", fields={"error": "surfaces-unreadable"}
        )
    excluded = [key for key in EXCLUDED_SURFACES if key in declared]
    for key in excluded:
        del declared[key]
    # The publish-rendered surfaces stand outside the
    # commit-time set (GR #2027): they render at the Pages
    # publish, so a commit touching their inputs regenerates
    # nothing here and a change standing on their outputs
    # is not this commit's business.
    for key in [
        key for key, surface in declared.items() if surface.placement == "publish"
    ]:
        del declared[key]
    if not declared:
        return Found(
            lines=[
                "This tree carries no generated surface with a "
                "render, so there is nothing to regenerate at "
                "commit time."
            ],
            status="PASS",
            fields={"triggered": 0, "surfaces": "", "files": ""},
        )
    staged = _staged_paths(top)
    outside = _outside_paths(top)
    if staged is None or outside is None:
        return Found(
            lines=[
                "git could not report this tree's state, so "
                "the hook cannot promise the commit's surfaces "
                "are the ones its sources derive. Nothing was "
                "rendered and the commit does not stand."
            ],
            status="FAIL",
            fields={"error": "git-status-failed"},
        )
    unstaged, untracked = outside
    outside_all = unstaged + untracked
    triggered: list[str] = []
    for key, surface in declared.items():
        if key == "baselines":
            if _baselines_triggered(top, staged):
                triggered.append(key)
        elif any(_touches(surface, rel) for rel in staged):
            triggered.append(key)
    if not triggered:
        return Found(
            lines=[
                "No generated surface's inputs stand in this "
                "commit; nothing to regenerate."
            ],
            status="PASS",
            fields={"triggered": 0, "surfaces": "", "files": ""},
        )
    blockers: dict[str, list[str]] = {}
    for key in triggered:
        surface = declared[key]
        if surface.tree_wide:
            bad = sorted(outside_all)
        else:
            bad = sorted(
                rel for rel in outside_all if _touches(surface, rel)
            )
        if bad:
            blockers[key] = bad
    if blockers:
        lines = [
            "This commit touches generated surfaces whose "
            "renders read the working tree, and these changes "
            "stand outside the commit:"
        ]
        for key in triggered:
            for rel in blockers.get(key, []):
                lines.append(f"  outside: {rel} (the {key} surface reads it)")
        lines.append(
            "Regenerating now would bake uncommitted state "
            "into the commit's generated files. Commit or "
            "stash them first, then commit again."
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "inputs-outside-the-commit", "surfaces": ",".join(triggered)},
        )
    claims_ref: str | None = None
    if "baselines" in triggered:
        claims_ref, problem = _claims_ref(top)
        if claims_ref is None:
            return Found(
                lines=[problem, "Nothing was rendered and the commit does not stand."],
                status="FAIL",
                fields={"error": "claims-unreadable", "surfaces": ",".join(triggered)},
            )
    board_dir = tempfile.TemporaryDirectory(prefix="gameright-commitrender-board-")
    board_snapshot = (
        Path(board_dir.name) / "board-records.json" if "roadmap" in triggered else None
    )
    _kind, _kind_value = _render_triggered(top, triggered, declared, board_snapshot, board_dir, claims_ref)
    if _kind == "return":
        return _kind_value
    candidates: list[str] = []
    for key in triggered:
        candidates += list(declared[key].paths)
        if key == "showcase":
            candidates += list(mergeregen._showcase_paths(top))
        if key == "roadmap":
            candidates.append(README_REL)
    candidates = sorted(set(candidates))
    index_paths = set(staged)
    # The staging set is the surfaces this act owns, never
    # the tree's ignored derived outputs (issue #1800): a
    # derived output standing unversioned under issue
    # #1747's settled form is not named into the add,
    # because git refuses an add that names an ignored
    # path, and the refusal would fail a commit whose
    # regeneration stands.
    ignored = _ignored_paths(top, candidates)
    addable = [
        rel
        for rel in candidates
        if rel not in ignored
        and ((top / rel).is_file() or rel in index_paths)
    ]
    if addable:
        code, _out, err = _git(top, "add", "--", *addable)
        if code != 0:
            return Found(
                lines=[
                    "The renders settled, but staging their "
                    f"output did not succeed: {err.strip()} "
                    "The regenerated files stand in the working "
                    "tree, unstaged; the commit does not stand."
                ],
                status="FAIL",
                fields={"error": "staging-failed", "surfaces": ",".join(triggered)},
            )
    after = _staged_paths(top)
    rode = sorted(set(after or []) - set(staged))
    lines = [
        "Regenerated at commit time: "
        + ", ".join(triggered)
        + ". The regenerated files ride this commit:"
    ]
    lines += [f"  rides this commit: {path}" for path in rode]
    if not rode:
        lines = [
            "Regenerated at commit time: "
            + ", ".join(triggered)
            + ". Every generated surface was already fresh; "
            "nothing further rides."
        ]
    for key in excluded:
        lines.append(
            f"The {key} surface stands outside the commit-time "
            "set (its retirement is graded on issue #1231) and "
            "was not rendered."
        )
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "triggered": len(triggered),
            "surfaces": ",".join(triggered),
            "files": ",".join(rode),
        },
    )
