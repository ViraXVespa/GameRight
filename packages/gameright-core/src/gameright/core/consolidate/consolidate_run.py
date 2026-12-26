from __future__ import annotations
import os
import tempfile
from pathlib import Path
from gameright.core import changelog, commitrender, mergeregen
from gameright.core.cisetup import COMMIT_EMAIL, COMMIT_NAME
from gameright.core.found import Found, _root, git_stand_down
from .commit_message import COMMIT_MESSAGE, _git, _git_out, _refuse, _render_surfaces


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
    _kind, _kind_value = _render_surfaces(root, surfaces, declared, board_snapshot, board_dir, claims_ref, outputs, lines, fields)
    if _kind == "return":
        return _kind_value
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
