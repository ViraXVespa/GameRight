from __future__ import annotations
import json
import shutil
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
    and the lease an assignment carries. ``seats`` is
    the surface's seat arrangement for the repo (GR
    #2361's slot form): where it stands configured,
    the pool stands that many slots — a standing dir
    per seat, holding the seat's tree, its install,
    and its scratch — and the arrangement, not the
    standing size figure, is the stock's count."""

    repo: str
    clone: str
    pool_root: str
    size: int = DEFAULT_POOL_SIZE
    lease_seconds: float = DEFAULT_LEASE_SECONDS
    seats: int = 0

    @property
    def stock(self) -> int:
        """The standing dirs the fill stands: the seat
        arrangement where one is configured, else the
        standing size figure."""
        return self.seats if self.seats > 0 else self.size

    def slot_dir(self, n: int) -> str:
        """The nth slot's standing dir under the bucket."""
        return str(Path(self.pool_root) / f"slot-{n}")

    def slot_tree(self, n: int) -> str:
        """The nth slot's tree: the worktree standing
        inside the slot dir, beside its storage."""
        return str(Path(self.slot_dir(n)) / "tree")

    def slot_venv(self, n: int) -> str:
        """The nth slot's install dir: the seat's own
        install, standing across the slot's occupants,
        refreshed when its tree changes."""
        return str(Path(self.slot_dir(n)) / "venv")

    def slot_scratch(self, n: int) -> str:
        """The nth slot's scratch dir: the seat's own
        scratch, cleaned in place by the queue's acts
        between occupants, never removed."""
        return str(Path(self.slot_dir(n)) / "scratch")

    def slot_number(self, path: str) -> int | None:
        """The slot a path stands in, or None: a slot
        tree's path names its slot (``slot-<n>/tree``),
        as does the slot dir itself."""
        parts = Path(path).parts
        root = Path(self.pool_root).parts
        if parts[:len(root)] != root \
                or len(parts) <= len(root):
            return None
        head = parts[len(root)]
        if not head.startswith("slot-"):
            return None
        try:
            return int(head[len("slot-"):])
        except ValueError:
            return None


@dataclass(frozen=True)
class PoolConfig:
    """The pools this act serves, by repo name."""

    repos: dict[str, RepoPool] = field(default_factory=dict)

    def resolve(self, name: str) -> str:
        """The configured key a stated repo resolves
        to — the one resolution every pool lookup
        reads (GR #3167): the name as stated where it
        stands configured, else its short name where
        that stands, else the configured key whose
        short name matches. A repo is stated in any
        of its forms — its configured key, the
        domain's full name, its short name — and the
        lookup answers to all of them; the dispatch
        side reads this same resolution, no second
        copy standing. A name no configured repo
        answers to refuses, naming what was asked
        and what stands configured."""
        if name in self.repos:
            return name
        short = name.rpartition("/")[2]
        if short in self.repos:
            return short
        for key in self.repos:
            if key.rpartition("/")[2] == short:
                return key
        raise PoolRefusal(
            f"no pool is configured for {name!r}: the "
            f"configured repos are "
            f"{', '.join(sorted(self.repos)) or 'none'} — "
            f"a repo answers to its configured key, its "
            f"full name, or its short name, and no "
            f"configured repo answers to {name!r}: "
            f"configure the pool for it first")

    def repo(self, name: str) -> RepoPool:
        return self.repos[self.resolve(name)]


def default_config(workspace: str | Path) -> PoolConfig:
    """The house's standing shape: every repo with a
    primary clone at the workspace root pools under
    the library bucket ``worktrees/<repo>``."""
    root = Path(workspace).expanduser()
    if not root.is_dir():
        raise PoolRefusal(
            f"the workspace root {root} does not stand: "
            f"there is no directory there to pool clones "
            f"from — name a standing workspace root (the "
            f"--workspace flag on the calling command), or "
            f"create the directory first")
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
    "size": n, "lease_seconds": s, "seats": k}}}`` —
    each field optional past the repo's name; ``seats``
    is the surface's seat arrangement for the repo,
    the slot form's stock count where it stands."""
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
            seats=int(spec.get("seats") or 0),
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

    def slot_trees(self) -> list[str]:
        """The slot trees standing in git's registry:
        each at its slot's ``tree`` path, in slot
        order."""
        found = []
        for path in self.list_trees():
            n = self.pool.slot_number(path)
            if n is not None and path == self.pool.slot_tree(n):
                found.append((n, path))
        return [path for _n, path in sorted(found)]

    def stand_slot_storage(self, n: int) -> str:
        """Stand the slot's storage: the slot dir and
        its install and scratch dirs stand, created
        where they do not — the dirs are the slot's
        standing form, never removed by any act.
        Returns the slot dir."""
        slot = Path(self.pool.slot_dir(n))
        (slot / "venv").mkdir(parents=True, exist_ok=True)
        (slot / "scratch").mkdir(parents=True, exist_ok=True)
        return str(slot)

    def clean_slot_scratch(self, n: int) -> None:
        """Clean the slot's scratch in place: every
        entry inside it removed, the dir itself
        standing — the queue's own cleaning act
        between a slot's occupants (GR #2361)."""
        scratch = Path(self.pool.slot_scratch(n))
        if not scratch.is_dir():
            scratch.mkdir(parents=True, exist_ok=True)
            return
        for entry in scratch.iterdir():
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry)
            else:
                entry.unlink()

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

    def clean_except(self, path: str, *names: str) -> bool:
        """Clean beside the named untracked dirs at the
        tree's root: every status entry an untracked
        entry under one of them, and nothing else
        standing. The queue's prepared dirs (the
        protocol cut, GR #2361) stand in a taken tree
        as the queue's own content, not as the holder's
        work — a read that must judge the holder's
        standing (the dispatch's read-back of its own
        take) reads the tree clean beside them, while
        any tracked change or any other untracked entry
        still reads unclean."""
        out = _git(self.pool.clone, "status", "--porcelain",
                   tree=path)
        if out.returncode != 0:
            return False
        for line in out.stdout.splitlines():
            if not line.startswith("?? "):
                return False
            entry = line[3:].strip().strip('"')
            if entry.split("/")[0] not in names:
                return False
        return True

    def main_merged(self, path: str) -> bool:
        """Whether origin/main already stands merged
        into the tree's head — the merge-beneath
        turn's no-pull read (GR #2361, slice 5)."""
        return _git(self.pool.clone, "merge-base",
                    "--is-ancestor", "origin/main", "HEAD",
                    tree=path).returncode == 0

    def merge_in_progress(self, path: str) -> bool:
        """Whether a merge already stands in the tree —
        the worker's own, which the queue's pull never
        touches."""
        return _git(self.pool.clone, "rev-parse",
                    "--verify", "--quiet", "MERGE_HEAD",
                    tree=path).returncode == 0

    def pull_main(self, path: str) -> tuple[str, list[str]]:
        """The merge-beneath pull: git's own merge of
        origin/main into the tree's branch, in three
        outcomes. ``pulled`` — the merge stands.
        ``conflict`` — the merge conflicted: the
        conflicted paths are read and the merge is
        aborted, so the tree stands as it stood, no
        half-merge. ``refused`` — git refused for
        another cause (the worker's uncommitted
        changes in the merge's path, a merge the
        worker itself left standing): nothing is
        touched, and the account names the refusal's
        first line. The merge stands under the tree's
        repo configuration identity — the substrate
        adds none."""
        if self.merge_in_progress(path):
            return "refused", [
                "a merge already stands in the tree: "
                "the queue does not touch it"]
        out = _git(self.pool.clone, "merge", "--no-edit",
                   "origin/main", tree=path)
        if out.returncode == 0:
            return "pulled", []
        unmerged = _git(self.pool.clone, "diff",
                        "--name-only", "--diff-filter=U",
                        tree=path)
        paths = [line.strip() for line
                 in unmerged.stdout.splitlines()
                 if line.strip()]
        if paths or self.merge_in_progress(path):
            _git(self.pool.clone, "merge", "--abort",
                 tree=path)
            return "conflict", paths
        account = (out.stderr.strip()
                   or out.stdout.strip()).splitlines()
        return "refused", [
            account[0][:200] if account
            else "git refused the merge"]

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
