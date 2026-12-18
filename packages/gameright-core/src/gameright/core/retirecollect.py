"""The retirement verifier's collectors (issue #1047).

Each collector reads one slice of a directory's evidence set
(see ``retireverify`` for the shape and the table). The
discipline is the house instance's, proven over several
hundred directories in the Cutter desk's library cleanup:

- git state through the shared ``found`` git seam; origin
  refs fetched once per repo per run (metadata only — the
  verifier writes nothing to a candidate's working tree).
- open PRs through the shared ``found`` gh seam, and only
  for a branch on a GitHub remote; a read that cannot
  complete leaves the item unread, and the table holds.
- live processes from the platform's process table —
  ``/proc`` where it stands, contamination-controlled
  (this process and its ancestors are skipped, so a
  verifier run never counts itself) — or from a table the
  caller supplies (``--process-table``: one
  ``pid<TAB>cwd<TAB>command line`` row per process), which
  is the route on platforms with no readable table.
- consumer references and the process table live in
  ``retirewatch``, the run's shared surfaces.

Every seam is a parameter, so the tests fixture git, gh and
the process table instead of touching a live machine.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from . import found
from .retireverify import Evidence
from .retirewatch import process_refs

COUNT_CAP = 200_000


def _abs(path: Path) -> Path:
    return Path(os.path.abspath(path))


def _git_dir_facts(git, path: Path) -> tuple[str, str] | None:
    """(common dir, git dir) as absolute paths, or None when
    rev-parse cannot read the directory as a git tree."""
    rc, common, _ = git(path, "rev-parse", "--git-common-dir")
    if rc != 0:
        return None
    rc, gitdir, _ = git(path, "rev-parse", "--git-dir")
    if rc != 0:
        return None

    def absolute(out: str) -> str:
        p = Path(out.strip())
        return str(p if p.is_absolute() else _abs(path / p))

    return absolute(common), absolute(gitdir)


def collect(
    path: Path,
    *,
    main: str = "main",
    fetch: bool = True,
    fetched: set[str] | None = None,
    process_rows: list[tuple[int, str, str]] | None = None,
    consumers: tuple[list[str], list[str]] | None = None,
    consumer_surfaces: int = 0,
    git=None,
    gh_json=None,
) -> Evidence:
    """One directory's full evidence set. Never raises on a
    directory's state: what cannot be read is recorded as
    unread, and the disposition table holds on it."""
    git = git or found._git
    gh_json = gh_json or found._gh_json
    fetched = fetched if fetched is not None else set()
    path = _abs(path)
    ev = Evidence(path=str(path), name=path.name)
    if process_rows is not None:
        ev.process_pids = process_refs(process_rows, str(path))
    if consumers is not None:
        ev.consumer_config_refs, ev.consumer_record_refs = consumers
        ev.consumer_surfaces = consumer_surfaces
    if not path.is_dir():
        ev.unreadable = "not a directory (missing, or a file)"
        return ev
    facts = _git_dir_facts(git, path)
    if facts is None:
        if (path / ".git").exists():
            ev.unreadable = (
                "git state unreadable (rev-parse fails; "
                "orphaned worktree?)"
            )
            return ev
        return _collect_non_git(ev, path)
    return _collect_git(
        ev, path, facts, main=main, fetch=fetch, fetched=fetched,
        git=git, gh_json=gh_json,
    )


def _collect_git(ev, path, facts, *, main, fetch, fetched, git, gh_json):
    common_abs, gitdir_abs = facts
    ev.kind = "git"
    ev.main_worktree = common_abs == gitdir_abs
    if fetch and common_abs not in fetched:
        fetched.add(common_abs)
        rc, _, _ = git(path, "remote", "get-url", "origin")
        if rc == 0:
            frc, _, _ = git(path, "fetch", "origin", "--quiet",
                            timeout=120)
            ev.refs_fetched = frc == 0
    rc, out, _ = git(path, "worktree", "list", "--porcelain")
    if rc == 0:
        ev.worktrees_registered = out.count("worktree ")
    rc, branch, _ = git(path, "branch", "--show-current")
    ev.branch = branch.strip() or None
    rc, head, _ = git(path, "rev-parse", "HEAD")
    if rc != 0:
        ev.kind = "unreadable"
        ev.unreadable = "no HEAD (empty repository?)"
        return ev
    ev.head = head.strip()
    rc, status, _ = git(path, "status", "--porcelain", timeout=60)
    if rc != 0:
        ev.kind = "unreadable"
        ev.unreadable = "git status failed — state unverifiable"
        return ev
    lines = status.splitlines() if status else []
    ev.modified = sum(1 for ln in lines if not ln.startswith("??"))
    ev.untracked = sum(1 for ln in lines if ln.startswith("??"))
    rc, _, _ = git(path, "remote", "get-url", "origin")
    has_origin = rc == 0
    ev.main_ref = f"origin/{main}" if has_origin else main
    rc, _, _ = git(path, "rev-parse", "--verify", ev.main_ref)
    if rc != 0:
        ev.kind = "unreadable"
        ev.unreadable = f"main ref {ev.main_ref} not readable"
        return ev
    rc, _, _ = git(path, "merge-base", "--is-ancestor", "HEAD",
                   ev.main_ref)
    if rc not in (0, 1):
        ev.kind = "unreadable"
        ev.unreadable = "merge-base against the main ref failed"
        return ev
    ev.head_in_main = rc == 0
    rc, ahead, _ = git(path, "rev-list", "--count",
                       f"{ev.main_ref}..HEAD")
    ev.commits_not_in_main = int(ahead.strip() or 0) if rc == 0 else None
    if ev.commits_not_in_main is None:
        ev.kind = "unreadable"
        ev.unreadable = "commit count against the main ref failed"
        return ev
    ev.unpushed = _unpushed(ev, path, has_origin, git)
    _open_prs(ev, path, has_origin, git, gh_json)
    return ev


def _unpushed(ev, path, has_origin, git) -> int | None:
    """Commits the branch's remote counterpart has never
    seen. A branch with no remote counterpart is judged
    against the main ref — the same set that decides
    merged — so a fully merged branch reads zero."""
    if ev.branch is None or not has_origin:
        return None
    rc, _, _ = git(path, "rev-parse", "--verify",
                   f"origin/{ev.branch}")
    if rc != 0:
        return ev.commits_not_in_main
    rc, ahead, _ = git(path, "rev-list", "--count",
                       f"origin/{ev.branch}..HEAD")
    return int(ahead.strip() or 0) if rc == 0 else None


def _repo_slug(remote: str) -> str | None:
    """The OWNER/REPO slug of a GitHub remote URL, or None
    when the remote is not a GitHub remote. Factored out as
    the PR read's one derivation, so tests fixture it
    instead of standing up a GitHub-shaped remote."""
    m = re.search(r"github\.com[:/]([^/]+)/([^/.]+)", remote or "")
    return f"{m.group(1)}/{m.group(2)}" if m else None


def _open_prs(ev, path, has_origin, git, gh_json) -> None:
    if ev.branch is None:
        ev.open_prs = []
        ev.open_pr_note = "detached HEAD — no branch for a PR to name"
        return
    if not has_origin:
        ev.open_prs = None
        ev.open_pr_note = "no origin remote to read PRs from"
        return
    _, remote, _ = git(path, "remote", "get-url", "origin")
    repo = _repo_slug(remote or "")
    if repo is None:
        ev.open_prs = None
        ev.open_pr_note = "origin is not a GitHub remote"
        return
    out = gh_json("pr", "list", "--repo", repo, "--head", ev.branch,
                  "--state", "open", "--json", "number")
    if out is None:
        ev.open_prs = None
        ev.open_pr_note = "the gh read failed"
        return
    ev.open_prs = [int(pr["number"]) for pr in out]


def _collect_non_git(ev, path: Path) -> Evidence:
    ev.kind = "non-git"
    count = 0
    capped = False
    nested: list[str] = []
    base_depth = len(path.parts)
    for dirpath, dirs, files in os.walk(path):
        depth = len(Path(dirpath).parts) - base_depth
        if depth >= 3:
            dirs[:] = []
        elif ".git" in dirs or os.path.isfile(
                os.path.join(dirpath, ".git")):
            nested.append(os.path.relpath(dirpath, path))
            if ".git" in dirs:
                dirs.remove(".git")
        count += len(files)
        if count > COUNT_CAP:
            capped = True
            break
    ev.file_count = count
    ev.count_capped = capped
    ev.nested_git = nested
    ev.venv = os.path.isfile(path / "pyvenv.cfg") or any(
        os.path.isfile(path / e / "pyvenv.cfg")
        for e in _listdir(path)
    )
    return ev


def _listdir(path: Path) -> list[str]:
    try:
        return os.listdir(path)
    except OSError:
        return []


