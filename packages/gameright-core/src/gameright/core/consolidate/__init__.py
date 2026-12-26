"""``gameright setup consolidate`` — generated-file
consolidation as one script call (issue #1403).

The act, in order:

1. **The stamps.** Every version file the tree declares
   (the changelog module's discovery: the manifest, the
   package inits, the MCP manifest, the starter copies)
   is aligned to the newest version the changelog
   records. A file whose standing version no changelog
   entry records is the named inconsistency — the act
   stops there, in plain words, before anything renders:
   a stamp with no record behind it is a person's to
   settle, never the act's to overwrite silently.
2. **The renders.** Every surface the tree declares —
   the same declarations the commit-time hook, the merge
   resolver, the verify read and ``setup generate``
   read, minus the standing exclusions — renders ungated
   through the commit-time dispatch itself
   (:func:`commitrender._render_surface`), each surface
   judged settled by the hook's own measure: two passes,
   the surface's output digests equal. The baselines
   render is the standing derivation: it banks the
   raises the renders measure, and the derivation itself
   composes resolve records over a standing fork (issue
   #1874), so a forked chain is the act's course, not
   its refusal; a raise beyond every recorded claim
   still refuses the act, in the derivation's own words
   carried in the render's output, and nothing commits.
3. **The commit, when asked.** ``--commit`` stages
   exactly the act's outputs — the surfaces' declared
   outputs and the stamp leg's moved files, nothing
   else the tree carries — and commits them under the
   tool identity (the ``setup ci`` identity: a
   consolidation commit is machinery's, never a
   person's), then runs the verify read over the
   committed tree and reports its verdict as the act's
   own: the act passes only when the tree it leaves
   verifies. Without ``--commit`` the outputs stand in
   the working tree and the report names the read that
   judges them once committed.

The act never pushes and never moves a branch (issue
#1676's law, as ``setup generate`` keeps it): its
landing route is the caller's, as the generate act's
is. It is ``setup generate``'s post-merge sibling:
generate pulls and remakes in a seat's tree before a
pull request opens; consolidate runs where a landing
has just moved a generated source and the surfaces owe
re-derivation — the generated-stale loop's own course
(issue #1846) drives it through the watch act's seams,
and a seat runs it by hand in the same place. No seat
judgment stands inside the act: the stamps, the
renders, the banking and the commit are the tree's own
machinery, sequenced.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from gameright.core import changelog, commitrender, mergeregen
from gameright.core.cisetup import COMMIT_EMAIL, COMMIT_NAME
from gameright.core.found import Found, _root, git_stand_down

COMMIT_MESSAGE = "Consolidate generated files (gameright setup consolidate)"


def _git(root: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True, text=True, env=env,
    )


def _git_out(root: Path, *args: str) -> str:
    proc = _git(root, *args)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def _refuse(lines: list[str], fields: dict, error: str) -> Found:
    return Found(
        lines=lines,
        status="FAIL",
        fields={**fields, "error": error},
    )


def consolidate_run(root: Path, *, commit: bool = False) -> Found:
    """The consolidation act over the tree at root: the
    stamps aligned, every declared surface rendered
    ungated and judged settled, and — under commit — the
    act's outputs committed under the tool identity and
    the committed tree verified."""
    root = Path(root)
    lines: list[str] = []
    base_fields = {"surfaces": "", "outputs": 0, "commit": ""}

    if commit:
        if _git_out(root, "status", "--porcelain"):
            return _refuse(
                [
                    "Consolidate: --commit stages exactly the "
                    "act's outputs, so the tree must stand clean "
                    "before the act; it carries standing changes. "
                    "Commit or set them aside first, or run "
                    "without --commit. Nothing was rendered."
                ],
                base_fields,
                "commit-over-dirty-tree",
            )
        if not _git_out(root, "symbolic-ref", "-q", "HEAD"):
            return _refuse(
                [
                    "Consolidate: --commit commits onto a "
                    "branch; the tree stands on a detached head. "
                    "Run without --commit, or name a branch "
                    "first. Nothing was rendered."
                ],
                base_fields,
                "commit-on-detached-head",
            )

    # The stamps: align every declared version file to the
    # changelog's newest recorded version.
    changelog_path = root / "CHANGELOG.md"
    if not changelog_path.is_file():
        return _refuse(
            [
                "Consolidate: no CHANGELOG.md stands in the "
                "tree, so no recorded version stands to align "
                "the stamps to. Nothing was rendered."
            ],
            base_fields,
            "no-changelog",
        )
    versions = changelog.changelog_versions(
        changelog_path.read_text(encoding="utf-8")
    )
    if not versions:
        return _refuse(
            [
                "Consolidate: CHANGELOG.md records no version, "
                "so no recorded version stands to align the "
                "stamps to. Nothing was rendered."
            ],
            base_fields,
            "no-recorded-version",
        )
    newest = versions[0]
    recorded = set(versions)
    stamp_files = [
        str(path.relative_to(root))
        for path in changelog.discover_version_files(root)
    ]
    for rel in stamp_files:
        standing = changelog.read_version_file(root / rel)
        if standing is not None and standing not in recorded:
            return _refuse(
                [
                    f"Consolidate: {rel} stands stamped "
                    f"{standing}, which no changelog entry "
                    f"records — the stamp has no record behind "
                    f"it. Record the version in CHANGELOG.md "
                    f"or correct the stamp; the act does not "
                    f"overwrite it silently. Nothing was "
                    f"rendered."
                ],
                base_fields,
                "stamp-without-record",
            )
    before = {
        rel: changelog.read_version_file(root / rel) for rel in stamp_files
    }
    changelog._stamp_version_files(root, newest)
    moved_stamps = sorted(
        rel for rel, standing in before.items() if standing != newest
    )
    for rel in moved_stamps:
        lines.append(f"stamp: {rel} aligned to {newest}")
    if not moved_stamps:
        lines.append(
            f"stamp: every version file already stands at {newest}"
        )

    # The renders: every declared surface, ungated, in the
    # commit-time hook's own loop and settle measure.
    declared, problems = mergeregen.surface_generated(root)
    if problems:
        lines += [
            "The tree's generated surfaces could not be read, "
            "so nothing was rendered:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        return _refuse(lines, base_fields, "surfaces-unreadable")
    excluded = [key for key in commitrender.EXCLUDED_SURFACES if key in declared]
    for key in excluded:
        del declared[key]
    surfaces = sorted(declared)
    fields = {
        "surfaces": ",".join(surfaces),
        "outputs": 0,
        "commit": "",
    }
    if not surfaces:
        lines.append(
            "This tree carries no generated surface with a "
            "render; the stamps stand as the act's whole work."
        )
    claims_ref: str | None = None
    if "baselines" in declared:
        claims_ref, problem = commitrender._claims_ref(root)
        if claims_ref is None:
            lines.append(problem)
            lines.append("Nothing was rendered.")
            return _refuse(lines, fields, "claims-unreadable")
    board_dir = tempfile.TemporaryDirectory(prefix="gameright-consolidate-board-")
    board_snapshot = (
        Path(board_dir.name) / "board-records.json"
        if "roadmap" in declared else None
    )
    outputs: set[str] = set(moved_stamps)
    try:
        for key in surfaces:
            surface = declared[key]
            digests: list[dict[str, str]] = []
            for board_pass in (1, 2):
                code, output = commitrender._render_surface(
                    root,
                    key,
                    board_snapshot=board_snapshot,
                    board_pass=board_pass,
                    claims_ref=claims_ref,
                )
                if code != 0:
                    tail = [
                        line for line in output.splitlines() if line.strip()
                    ]
                    lines.append(
                        f"The {key} render did not succeed, so "
                        "the act does not stand. Its output ended:"
                    )
                    lines += [f"  {line}" for line in tail[-5:]]
                    lines.append(
                        "The working tree holds whatever the "
                        "renders wrote before the failure; "
                        "nothing was committed."
                    )
                    return _refuse(lines, fields, "render-failed")
                digests.append(mergeregen._surface_digests(root, surface))
            if digests[0] != digests[1]:
                unsettled = sorted(
                    path
                    for path in set(digests[0]) | set(digests[1])
                    if digests[0].get(path) != digests[1].get(path)
                )
                lines.append(
                    "The consolidation did not settle: a second "
                    f"render pass changed the {key} surface's "
                    "files again:"
                )
                lines += [f"  unsettled: {path}" for path in unsettled]
                lines.append(
                    "A render that moves its own output is a "
                    "defect in the render or its source — fix "
                    "it, then run the act again."
                )
                return _refuse(lines, fields, "render-not-idempotent")
            outputs.update(surface.paths)
            if key == "showcase":
                outputs.update(mergeregen._showcase_paths(root))
            if key == "roadmap":
                outputs.add(commitrender.README_REL)
            lines.append(f"surface: {key} rendered and settled")
    finally:
        board_dir.cleanup()
    for key in excluded:
        lines.append(
            f"surface: {key} stands outside the act — that "
            "component's retirement is graded on its own "
            "issue (#1231), and it is not re-rendered here."
        )
    fields["outputs"] = len(outputs)

    if not commit:
        lines.append(
            "The act's outputs stand in the working tree, "
            "uncommitted; `gameright setup verify` judges "
            "them once they are committed, or re-run with "
            "--commit to commit them under the tool identity "
            "in this act."
        )
        return Found(lines=lines, status="PASS", fields=fields)

    staged = sorted(outputs)
    if staged:
        proc = _git(root, "add", "-A", "--", *staged)
        if proc.returncode != 0:
            lines.append(
                "The renders settled, but staging the act's "
                f"outputs did not succeed: {proc.stderr.strip()} "
                "The consolidated files stand in the working "
                "tree, unstaged; nothing was committed."
            )
            return _refuse(lines, fields, "staging-failed")
    if not _git_out(root, "diff", "--cached", "--name-only"):
        lines.append(
            "The tree already stands consolidated; nothing "
            "to commit."
        )
        return Found(lines=lines, status="PASS", fields=fields)
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": COMMIT_NAME,
        "GIT_AUTHOR_EMAIL": COMMIT_EMAIL,
        "GIT_COMMITTER_NAME": COMMIT_NAME,
        "GIT_COMMITTER_EMAIL": COMMIT_EMAIL,
    }
    proc = _git(root, "commit", "-q", "-m", COMMIT_MESSAGE, env=env)
    if proc.returncode != 0:
        lines.append(
            "The commit refused: "
            f"{(proc.stderr or proc.stdout).strip()}"
        )
        return _refuse(lines, fields, "commit-refused")
    sha = _git_out(root, "rev-parse", "HEAD")
    fields["commit"] = sha
    lines.append(f"commit: {sha} under the tool identity ({COMMIT_NAME})")
    verdict = commitrender.verify_generated(root)
    for line in verdict.lines:
        lines.append(f"verify: {line}")
    if verdict.status != "PASS":
        lines.append(
            "The committed tree does not verify — the commit "
            "stands named above and the failure is the verify "
            "read's own, cured forward, never by rewriting "
            "the commit."
        )
        return _refuse(lines, fields, "verify-failed")
    lines.append("verify: the committed tree verifies")
    return Found(lines=lines, status="PASS", fields=fields)


def consolidate(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup consolidate``."""
    root = _root(ctx)
    down = git_stand_down(
        root,
        "The consolidation",
        "the renders and the commit — there is no branch "
        "to render into and no index to stage into",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    found = consolidate_run(
        root, commit=bool(getattr(ctx.args, "commit", False))
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
