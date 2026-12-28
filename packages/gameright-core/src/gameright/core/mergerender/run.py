from __future__ import annotations
import tempfile
from pathlib import Path
from .. import generate, mergeregen
from ..cisetup import COMMIT_EMAIL, COMMIT_NAME
from ..commitrender import README_REL, _invocation, _render_surface
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from ..generateall.all import _merge_in_progress
from ..mergeregen import publish_rendered, surface_generated
from ..registry import load_registry


def _refuse(lines: list[str], fields: dict, error: str) -> Found:
    return Found(
        lines=lines, status="FAIL", fields={**fields, "error": error}
    )


def _registry_read_back(top: Path) -> list[str]:
    """The render's read-back over the registry surfaces:
    the rendered files stand fresh against the landed
    registry, and the rendered job index agrees with it.
    Returns the disagreements, in plain words; an empty list
    is the act's verdict standing."""
    registry = load_registry()
    problems: list[str] = []
    for name in generate.stale_files(top, registry):
        problems.append(
            f"generated/{name} does not stand as the landed "
            "registry renders it"
        )
    jobs_path = top / "generated" / generate.JOBS_FILE
    if jobs_path.is_file():
        for disagreement in generate.jobs_disagreements(
            jobs_path.read_text(encoding="utf-8"), registry
        ):
            problems.append(f"the job index: {disagreement}")
    else:
        problems.append(
            "generated/jobs.md does not stand after the render"
        )
    return problems


def merge_render_run(root: Path, *, commit: bool = False) -> Found:
    """The on-demand render over the tree at root: render
    every publish-rendered surface on the tree as it
    stands, read the registry surfaces back, and — under
    commit — commit exactly the act's own outputs under
    the tool identity.

    This is the Pages publish's act and a seat's
    materialization in one command: the publish pipeline
    fires it on the landed tree, and a seat fires it in
    its own tree to stand the renders it reads. Refuses,
    rendering nothing, when the tree is not a git tree,
    when a merge stands in progress (a render over a
    half-merged tree would bake the merge's unfinished
    state in), when its surfaces cannot be read, and —
    under commit — when the tree carries standing changes
    or stands on a detached head: the act's commit carries
    its own outputs only, onto a branch. In a tree
    carrying the publish form the act's outputs are
    unversioned instances, so under commit it makes no
    commit, as the staging below provides. A render that
    fails or does not settle, and a read-back that
    disagrees, fail the act after their surface, naming it;
    the surfaces already rendered stand rendered in the
    working tree and the act is re-runnable. The act never
    pushes: its landing route is the caller's.
    """
    base_fields: dict = {"surfaces": "", "rendered": "", "files": "", "committed": ""}
    if not root.is_dir():
        return _missing_root(root, "a tree to render the publish-rendered surfaces of")
    code, out, _err = _git(root, "rev-parse", "--show-toplevel")
    if code != 0:
        return _refuse(
            [
                f"{root} is not inside a git working tree, so "
                "there is no merged tree for the act to render "
                "on. Nothing was rendered."
            ],
            base_fields,
            "not-a-git-tree",
        )
    top = Path(out.strip())
    if _merge_in_progress(top):
        return _refuse(
            [
                "A merge stands in progress in this tree, so "
                "nothing was rendered: a render over a "
                "half-merged tree would bake the merge's "
                "unfinished state into the generated files. "
                "Finish the merge (or abort it), then run "
                "the act again."
            ],
            base_fields,
            "merge-in-progress",
        )
    if commit:
        code, out, _err = _git(top, "status", "--porcelain")
        if code != 0 or out.strip():
            return _refuse(
                [
                    "Merge render: --commit stages exactly "
                    "the act's outputs, so the tree must stand "
                    "clean before the act; it carries standing "
                    "changes. Commit or set them aside first, "
                    "or run without --commit. Nothing was "
                    "rendered."
                ],
                base_fields,
                "commit-over-dirty-tree",
            )
        code, _out, _err = _git(top, "symbolic-ref", "--quiet", "HEAD")
        if code != 0:
            return _refuse(
                [
                    "Merge render: --commit commits onto a "
                    "branch; the tree stands on a detached "
                    "head. Run without --commit, or name a "
                    "branch first. Nothing was rendered."
                ],
                base_fields,
                "commit-on-detached-head",
            )
    declared, problems = surface_generated(top)
    if problems:
        lines = [
            "The tree's generated surfaces could not be read, "
            "so nothing was rendered:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        return _refuse(lines, base_fields, "surfaces-unreadable")
    targets = publish_rendered(declared)
    if not targets:
        return Found(
            lines=[
                "This tree carries no publish-rendered surface "
                "(no registry, protocol, code map, roadmap or "
                "showcase stands in it), so the render stands "
                "down: nothing was rendered."
            ],
            status="PASS",
            fields=base_fields,
        )
    code, out, _err = _git(top, "rev-parse", "--short", "HEAD")
    landed = out.strip() if code == 0 else ""
    lines = [
        "Merge render: the surfaces that render at the "
        f"publish, over the tree at {landed or 'HEAD'} — "
        + ", ".join(targets)
        + "."
    ]
    board_dir = tempfile.TemporaryDirectory(prefix="gameright-mergerender-board-")
    board_snapshot = (
        Path(board_dir.name) / "board-records.json" if "roadmap" in targets else None
    )
    rendered: dict[str, list[str]] = {}
    fresh: list[str] = []
    try:
        for key, surface in targets.items():
            before = mergeregen._surface_digests(top, surface)
            digests: list[dict[str, str]] = []
            for board_pass in (1, 2):
                code, output = _render_surface(
                    top,
                    key,
                    board_snapshot=board_snapshot,
                    board_pass=board_pass,
                    claims_ref=None,
                )
                if code != 0:
                    tail = [
                        line for line in output.splitlines() if line.strip()
                    ]
                    fail = list(lines)
                    fail.append(
                        f"`{_invocation(key, None)}` did not "
                        "succeed, so the merge act does not "
                        "stand. Its output ended:"
                    )
                    fail += [f"  {line}" for line in tail[-5:]]
                    fail.append(
                        "The surfaces already rendered stand "
                        "rendered in the working tree; the "
                        "rest stand as they were. Cure the "
                        "render, then run the act again."
                    )
                    return _refuse(
                        fail,
                        {
                            **base_fields,
                            "surfaces": ",".join(targets),
                            "rendered": ",".join(rendered),
                            "surface": key,
                        },
                        "render-failed",
                    )
                digests.append(mergeregen._surface_digests(top, surface))
            if digests[0] != digests[1]:
                unsettled = sorted(
                    path
                    for path in set(digests[0]) | set(digests[1])
                    if digests[0].get(path) != digests[1].get(path)
                )
                fail = list(lines)
                fail.append(
                    "The regeneration did not settle: a "
                    "second render pass over the tree the "
                    f"first produced changed the {key} "
                    "surface's files again:"
                )
                fail += [f"  unsettled: {path}" for path in unsettled]
                fail.append(
                    "A render that moves its own output is a "
                    "defect in the render or its source — fix "
                    "it, then run the act again."
                )
                return _refuse(
                    fail,
                    {
                        **base_fields,
                        "surfaces": ",".join(targets),
                        "rendered": ",".join(rendered),
                        "surface": key,
                        "files": ",".join(unsettled),
                    },
                    "render-not-idempotent",
                )
            moved = sorted(
                path
                for path in set(before) | set(digests[0])
                if before.get(path) != digests[0].get(path)
            )
            if moved:
                rendered[key] = moved
            else:
                fresh.append(key)
    finally:
        board_dir.cleanup()
    if "registry" in targets:
        problems = _registry_read_back(top)
        if problems:
            fail = list(lines)
            fail.append(
                "The read-back disagrees: the rendered "
                "registry surfaces do not stand as the landed "
                "registry derives them:"
            )
            fail += [f"  read-back: {problem}" for problem in problems]
            fail.append(
                "The renders stand in the working tree, "
                "uncommitted. Cure the disagreement, then "
                "run the act again."
            )
            return _refuse(
                fail,
                {
                    **base_fields,
                    "surfaces": ",".join(targets),
                    "rendered": ",".join(rendered),
                },
                "read-back-failed",
            )
        lines.append(
            "Read-back: the rendered registry surfaces stand "
            "fresh against the landed registry, and the job "
            "index agrees with it."
        )
    for key in targets:
        if key in rendered:
            lines.append(f"Rendered: the {key} surface.")
            lines += [f"  rendered: {path}" for path in rendered[key]]
        else:
            lines.append(
                f"Fresh: the {key} surface — its files "
                "already matched their settled render."
            )
    all_files = sorted(
        path for paths in rendered.values() for path in paths
    )
    fields = {
        "surfaces": ",".join(targets),
        "rendered": ",".join(rendered),
        "files": ",".join(all_files),
        "committed": "",
    }
    if not commit:
        lines.append(
            "The renders stand in the working tree, "
            "uncommitted; --commit commits exactly the act's "
            "outputs under the tool identity."
        )
        return Found(lines=lines, status="PASS", fields=fields)
    if not rendered:
        lines.append(
            "Every publish-rendered surface already stands "
            "as its render derives it, so the act makes no "
            "commit."
        )
        return Found(lines=lines, status="PASS", fields=fields)
    candidates = sorted(
        {
            path
            for key in rendered
            for path in targets[key].paths
        }
        | ({README_REL} if "roadmap" in rendered else set())
    )
    # The staging set is the act's own outputs, never the
    # tree's ignored derived outputs (issue #1800): an
    # unversioned instance — the MCP catalogue, the rendered
    # site — is not named into the add, because git refuses
    # an add that names an ignored path.
    ignored = _ignored_paths(top, candidates)
    code, out, _err = _git(top, "ls-files", "-z")
    tracked = (
        {token for token in out.split("\0") if token} if code == 0 else set()
    )
    addable = [
        rel
        for rel in candidates
        if rel not in ignored and ((top / rel).is_file() or rel in tracked)
    ]
    if addable:
        code, _out, err = _git(top, "add", "--", *addable)
        if code != 0:
            lines.append(
                "The renders settled, but staging their "
                f"output did not succeed: {err.strip()} The "
                "regenerated files stand in the working "
                "tree, unstaged."
            )
            return _refuse(lines, fields, "staging-failed")
        code, out, _err = _git(
            top, "diff", "--cached", "--name-only", "--", *addable
        )
        staged = (
            sorted(line for line in out.splitlines() if line.strip())
            if code == 0
            else []
        )
    else:
        staged = []
    if not staged:
        lines.append(
            "The renders moved only unversioned outputs (the "
            "MCP catalogue, the rendered site), which no "
            "commit carries, so the act makes no commit."
        )
        return Found(lines=lines, status="PASS", fields=fields)
    subject = (
        "Generated surfaces, rendered by "
        "gameright setup merge-render"
    )
    body = (
        f"Rendered over {landed or 'HEAD'}: "
        + ", ".join(sorted(rendered))
        + ". Every file in this commit is a render of the "
        "tree it stands on; no decisions stand in it "
        "(GR #2027)."
    )
    code, _out, err = _git(
        top,
        "-c", f"user.name={COMMIT_NAME}",
        "-c", f"user.email={COMMIT_EMAIL}",
        "commit", "-m", subject, "-m", body,
    )
    if code != 0:
        lines.append(
            "The renders settled and stand staged, but the "
            f"commit did not succeed: {err.strip()}"
        )
        return _refuse(lines, fields, "commit-failed")
    code, out, _err = _git(top, "rev-parse", "--short", "HEAD")
    fields["committed"] = out.strip() if code == 0 else ""
    lines.append(
        "Committed under the tool identity: "
        + ", ".join(staged)
        + f" ({fields['committed']}). The act never pushes; "
        "its caller lands the commit."
    )
    return Found(lines=lines, status="PASS", fields=fields)


def merge_render(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup merge-render``."""
    root = _root(ctx)
    down = git_stand_down(
        root,
        "The merge render",
        "the renders and the commit — there is no branch "
        "to render into and no index to stage into",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    found = merge_render_run(
        root, commit=bool(getattr(ctx.args, "commit", False))
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
