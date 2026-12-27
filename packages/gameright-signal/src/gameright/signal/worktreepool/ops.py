from __future__ import annotations
import json
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from .changes import DEFAULT_LEASE_SECONDS, DEFAULT_POOL_SIZE


class PoolRefusal(RuntimeError):
    """A pool act refused, in plain words: no prepared
    tree stands free, the named tree is not the
    caller's to return, the branch already stands."""


@dataclass(frozen=True)
class RepoPool:
    """One repo's pool: its primary clone, the bucket
    its trees stand in, how many trees stand prepared,
    and the lease an assignment carries."""

    repo: str
    clone: str
    pool_root: str
    size: int = DEFAULT_POOL_SIZE
    lease_seconds: float = DEFAULT_LEASE_SECONDS


@dataclass(frozen=True)
class PoolConfig:
    """The pools this act serves, by repo name."""

    repos: dict[str, RepoPool] = field(default_factory=dict)

    def repo(self, name: str) -> RepoPool:
        pool = self.repos.get(name)
        if pool is None:
            raise PoolRefusal(
                f"no pool is configured for {name!r}: the "
                f"configured repos are "
                f"{', '.join(sorted(self.repos)) or 'none'} — "
                f"name one of them, or configure the pool "
                f"for {name} first")
        return pool


def default_config(workspace: str | Path) -> PoolConfig:
    """The house's standing shape: every repo with a
    primary clone at the workspace root pools under
    the library bucket ``worktrees/<repo>``."""
    root = Path(workspace).expanduser()
    repos: dict[str, RepoPool] = {}
    for clone in sorted(root.iterdir()):
        if clone.is_dir() and (clone / ".git").exists():
            repos[clone.name] = RepoPool(
                repo=clone.name,
                clone=str(clone),
                pool_root=str(root / "worktrees" / clone.name),
            )
    return PoolConfig(repos=repos)


def load_config(path: str | Path | None,
                workspace: str | Path) -> PoolConfig:
    """A config file's pools where one stands, else
    the default shape. The file's form: ``{"repos":
    {"<repo>": {"clone": ..., "pool_root": ...,
    "size": n, "lease_seconds": s}}}`` — each field
    optional past the repo's name."""
    if path is None:
        return default_config(workspace)
    data = json.loads(Path(path).read_text())
    root = Path(workspace).expanduser()
    repos: dict[str, RepoPool] = {}
    for name, spec in (data.get("repos") or {}).items():
        spec = spec or {}
        repos[name] = RepoPool(
            repo=name,
            clone=str(spec.get("clone") or root / name),
            pool_root=str(spec.get("pool_root")
                          or root / "worktrees" / name),
            size=int(spec.get("size") or DEFAULT_POOL_SIZE),
            lease_seconds=float(
                spec.get("lease_seconds")
                or DEFAULT_LEASE_SECONDS),
        )
    return PoolConfig(repos=repos)


def _git(clone: str, *args: str, tree: str | None = None) -> \
        subprocess.CompletedProcess:
    cmd = ["git", "-C", tree or clone, *args]
    return subprocess.run(cmd, capture_output=True, text=True)


class WorktreeOps:
    """The git acts a pool runs on one repo's clone:
    the substrate's own operations, each returning its
    result for the caller to judge — nothing here
    journals, decides, or hides a failure."""

    def __init__(self, pool: RepoPool):
        self.pool = pool

    def fetch(self) -> bool:
        return _git(self.pool.clone, "fetch", "--quiet",
                    "origin").returncode == 0

    def main_head(self) -> str:
        out = _git(self.pool.clone, "rev-parse", "origin/main")
        return out.stdout.strip() if out.returncode == 0 else ""

    def current_branch(self, path: str) -> str:
        """The branch the tree at ``path`` stands on, or
        "" where it stands detached (a prepared tree) or
        cannot be read."""
        out = _git(self.pool.clone, "branch", "--show-current",
                   tree=path)
        return out.stdout.strip() if out.returncode == 0 else ""

    def list_trees(self) -> list[str]:
        out = _git(self.pool.clone, "worktree", "list",
                   "--porcelain")
        if out.returncode != 0:
            return []
        return [
            line.split(" ", 1)[1]
            for line in out.stdout.splitlines()
            if line.startswith("worktree ")
        ]

    def pool_trees(self) -> list[str]:
        root = str(Path(self.pool.pool_root)) + "/"
        return sorted(
            p for p in self.list_trees()
            if p.startswith(root)
            and Path(p).name.startswith("pool-"))

    def add_tree(self, path: str, base: str) -> bool:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        return _git(
            self.pool.clone, "worktree", "add", "--detach",
            path, base).returncode == 0

    def add_tree_on_branch(self, path: str, branch: str,
                           base: str) -> bool:
        """A course's tree, born on its own branch: one
        ``worktree add -b`` act — the branch and the tree
        stand or fall together (GR #2246)."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        return _git(
            self.pool.clone, "worktree", "add", "-b",
            branch, path, base).returncode == 0

    def move_tree(self, old: str, new: str) -> bool:
        """Move a standing tree to a new path, git's
        registry carrying the move: one ``worktree
        move`` act (GR #2246's take — a prepared tree
        becomes its course's tree at the course's
        path, the checkout itself untouched)."""
        Path(new).parent.mkdir(parents=True, exist_ok=True)
        return _git(self.pool.clone, "worktree", "move",
                    old, new).returncode == 0

    def branch_stands(self, branch: str) -> bool:
        return _git(self.pool.clone, "rev-parse", "--verify",
                    f"refs/heads/{branch}").returncode == 0

    def remove_tree(self, path: str) -> bool:
        gone = _git(self.pool.clone, "worktree", "remove",
                    "--force", path).returncode == 0
        _git(self.pool.clone, "worktree", "prune")
        return gone or not Path(path).exists()

    def head(self, path: str) -> str:
        out = _git(self.pool.clone, "rev-parse", "HEAD",
                   tree=path)
        return out.stdout.strip() if out.returncode == 0 else ""

    def clean(self, path: str) -> bool:
        out = _git(self.pool.clone, "status", "--porcelain",
                   tree=path)
        return out.returncode == 0 and not out.stdout.strip()

    def sync(self, path: str) -> bool:
        """The reset act: the tree cleaned and back at
        origin/main, verified — the checkout detached
        to main's head, tracked changes reset, untracked
        files cleaned, and the standing state read back
        before the act is called done."""
        if _git(self.pool.clone, "checkout", "--detach",
                "origin/main",
                tree=path).returncode != 0:
            return False
        if _git(self.pool.clone, "reset", "--hard",
                "origin/main",
                tree=path).returncode != 0:
            return False
        if _git(self.pool.clone, "clean", "-fd",
                tree=path).returncode != 0:
            return False
        return self.clean(path) \
            and self.head(path) == self.main_head()

    def checkout_branch(self, path: str, branch: str) -> \
            tuple[bool, str]:
        if _git(self.pool.clone, "rev-parse", "--verify",
                f"refs/heads/{branch}").returncode == 0:
            return False, (
                f"the branch {branch} already stands in "
                f"{self.pool.repo}: name the seat's own "
                f"branch, or land and delete the standing "
                f"one first")
        out = _git(self.pool.clone, "checkout", "-b", branch,
                   tree=path)
        if out.returncode != 0:
            return False, out.stderr.strip()[:200]
        return True, ""

    def delete_branch(self, branch: str) -> bool:
        return _git(self.pool.clone, "branch", "-D",
                    branch).returncode == 0


def now_seconds() -> float:
    return time.time()
