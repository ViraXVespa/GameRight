from __future__ import annotations
import tempfile
from pathlib import Path
from .. import __version__, contract, mergeregen
from ..cisetup import (
    ABSENT_DIGEST,
    BASELINE_RELS,
    COMMIT_EMAIL,
    COMMIT_NAME,
    RENDER_COMMANDS,
    render_invocation,
    render_toolset,
)
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from ..mergeregen import GeneratedSurface, _pattern_matches, surface_generated
from .outside_paths import _baselines_triggered, _invocation, _render_surface, _touches


def _triggered_surfaces(
    top: Path, declared: dict[str, GeneratedSurface], changed: list[str]
) -> list[str]:
    """The surfaces a change set triggers, by the hook's
    own discipline (issue #1399): a surface stands
    triggered when a changed path stands in its declared
    inputs or outputs — the baselines surface by its own
    rule, as in :func:`commit_render_run`. The verify
    read's scoping reads the declarations exactly as the
    commit-time act does, so the two never disagree about
    what a change touches."""
    triggered: list[str] = []
    for key, surface in declared.items():
        if key == "baselines":
            if _baselines_triggered(top, changed):
                triggered.append(key)
        elif any(_touches(surface, rel) for rel in changed):
            triggered.append(key)
    return triggered


def _verify_declared(top, declared, board_snapshot, board_dir, report, stale, changed):
    try:
        for key, surface in declared.items():
            scratch_dir = tempfile.TemporaryDirectory(prefix="gameright-verify-")
            scratch = Path(scratch_dir.name) / "tree"
            code, _out, err = _git(
                top, "worktree", "add", "--detach", str(scratch), "HEAD",
                timeout=300,
            )
            if code != 0:
                scratch_dir.cleanup()
                return ("return", Found(
                    lines=[
                        "git could not stand a scratch worktree "
                        f"of HEAD, so the {key} surface was not "
                        f"verified: {err.strip()}",
                        "Nothing was verified and nothing was written.",
                    ],
                    status="FAIL",
                    fields={"error": "worktree-failed", "surface": key},
                ))
            try:
                standing = mergeregen._surface_digests(scratch, surface)
                digests: list[dict[str, str]] = []
                failed_output: str | None = None
                for board_pass in (1, 2):
                    code, output = _render_surface(
                        scratch,
                        key,
                        board_snapshot=board_snapshot,
                        board_pass=board_pass,
                        claims_ref=None,
                    )
                    if code != 0:
                        failed_output = output
                        break
                    digests.append(mergeregen._surface_digests(scratch, surface))
            finally:
                _git(top, "worktree", "remove", "--force", str(scratch), timeout=300)
                scratch_dir.cleanup()
            if failed_output is not None:
                tail = [
                    line for line in failed_output.splitlines() if line.strip()
                ]
                if key == "roadmap":
                    report.append(
                        "unverified: the roadmap render did not "
                        "complete, so its committed copy stands "
                        "unjudged by this read. Its output ended:"
                    )
                    report += [f"  {line}" for line in tail[-5:]]
                    continue
                lines = [
                    f"`{_invocation(key, None)}` did not succeed, "
                    f"so the {key} surface cannot be verified. "
                    "Its output ended:"
                ]
                lines += [f"  {line}" for line in tail[-5:]]
                lines.append(
                    "Nothing was written to the judged tree; "
                    "the scratch worktree was removed."
                )
                return ("return", Found(
                    lines=lines,
                    status="FAIL",
                    fields={
                        "error": "render-failed",
                        "surface": key,
                        "surfaces": ",".join(declared),
                    },
                ))
            if digests[0] != digests[1]:
                unsettled = sorted(
                    path
                    for path in set(digests[0]) | set(digests[1])
                    if digests[0].get(path) != digests[1].get(path)
                )
                lines = [
                    f"The {key} surface's regeneration did not "
                    "settle: a second render pass over the tree "
                    "the first produced changed its files again:"
                ]
                lines += [f"  unsettled: {path}" for path in unsettled]
                lines.append(
                    "A render that moves its own output is a "
                    "defect in the render or its source — fix "
                    "it, then verify again. Nothing was written "
                    "to the judged tree."
                )
                return ("return", Found(
                    lines=lines,
                    status="FAIL",
                    fields={
                        "error": "render-not-idempotent",
                        "surface": key,
                        "files": ",".join(unsettled),
                        "surfaces": ",".join(declared),
                    },
                ))
            moved = sorted(
                path
                for path in set(standing) | set(digests[0])
                if standing.get(path) != digests[0].get(path)
            )
            # The unversioned-instance judgement (issue
            # #1747): a declared output that does not stand
            # in the judged tree cannot be stale — there is
            # no committed copy to stand behind its render.
            # The render materializes it, and the settle
            # above is its whole judgement; only an output
            # that stands committed and differs from its
            # settled render is stale.
            materialized = [
                path
                for path in moved
                if standing.get(path) in (None, ABSENT_DIGEST)
            ]
            changed = [
                path
                for path in moved
                if standing.get(path) not in (None, ABSENT_DIGEST)
            ]
            if not moved:
                report.append(
                    f"fresh: the {key} surface — every committed "
                    "file matches its settled render."
                )
            elif key == "roadmap":
                report.append(
                    "note: the roadmap's committed render stands "
                    "behind the board this read rendered against "
                    "— a regeneration note, not a failure (the "
                    "roadmap check's standing discipline): the "
                    "next roadmap render refreshes it:"
                )
                report += [f"  behind: {path}" for path in moved]
            else:
                if materialized:
                    report.append(
                        f"materialized: the {key} surface — "
                        "declared outputs stand unversioned in "
                        "the judged tree, and the settled render "
                        "materializes them:"
                    )
                    report += [
                        f"  materialized: {path}" for path in materialized
                    ]
                if changed:
                    stale[key] = changed
    finally:
        board_dir.cleanup()
    return ("ok", changed)
