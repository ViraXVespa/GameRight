"""The worktree assignment pool (GR #1731, staged
against GR #1506): prepared worktrees assigned to seats
as the system's own act, the assignment standing in
the journal.

The Author's idea, in GR #1506's record (her words,
2026-12-19): "a series of worktrees that can be quickly
cleaned up and synced with main and a sorting queue to
assign the worktrees to workers." Her Question 8 answer
settled the piece's standing — set it up as a system in
the rebuild — and her seating note governs its shape,
verbatim: "It should be self seating for remote agent
surfaces, with assignment managed by the issues board
and proper triaging." A surface seats itself: it reads
the board, takes its claim at the trigger (GR #1729's
derivation), and takes its tree from this pool in the
same act. No desk's hand places a worker in a tree.

What stands here:

- **The pool.** Per repo, a standing set of prepared
  worktrees under the library system's bucket
  (``worktrees/<repo>/pool-<n>``) — created, synced,
  and reaped by this system, not by each seat ad hoc.
  A prepared tree stands clean at ``origin/main``,
  verified: the reset is the pool's first discipline
  (GR #1506's hazard — a standing checkout silently
  diverged is the wedge the house has already paid
  for), and a tree whose reset cannot be verified is
  quarantined, never handed out on a hope.
- **The assignment.** Assigning a tree is the pool's
  act, journaled as it happens: ``worktree.prepared``,
  ``worktree.assigned``, ``worktree.released``,
  ``worktree.quarantined``. An assignment carries the
  seat's branch (created in the tree at the assignment)
  and a lease — the claims system's own two hours
  (GR #1460) unless configured otherwise — and the
  cycle reaps an expired lease by the release act,
  so a seat that never returns its tree does not hold
  it forever. A release is the reset act: the seat's
  branch deleted, the tree cleaned and back at
  ``origin/main``, verified before the release stands
  in the journal; a tree that fails the reset is
  quarantined and leaves the pool's record.
- **The derivation.** The pool's standing state is a
  derivation of the journal, in claiming's form
  (GR #1729): :func:`pool_change` states the movement
  one envelope effects, pure over the envelope; the
  standing projection applies it in the append's
  transaction (``standing_worktrees``); a prime
  re-derives it from the whole log; the JSONL store
  folds on the ask. The pool's state is therefore
  readable from the board's own surfaces — the
  journal's readers read rows, never ``git worktree
  list`` — where the router once read git's registry
  live and the library helper prepared trees outside
  the system (GR #1716's D6).

What this build adopts, named: the library helper's
buckets and index discipline (the pool's trees stand
in its ``worktrees/<repo>`` bucket, created through
``git worktree`` on the repo's primary clone, as the
helper creates them); the claims system's expiry form
(the two-hour lease, sweep-proven there); git's own
worktree registry as the substrate the acts run on —
the registry is the mechanism, never the record.

**The placement rider, stated as it stands.** The
card's acceptance asks the rider settled on the face
before the build, in the Author's words or by her
ruling: among the internal writers (GR #1727), where
the Author first placed the piece, or inside the
Surface Adapter's governing logics (GR #1723), where
her Question 4 shape puts uniform logic of its kind.
No such settlement stands on the face — her seating
note governs the piece and states the rider open
beside it. This build therefore builds the decided
parts — the pool, the assignment acts, the journal
derivation, the read — as a component either
placement consumes unchanged, and leaves the one
question the rider actually asks open on the face:
**which standing process drives the cycle** (an
internal writer deriving assignments from journal
triggers, or a governing logic inside the Adapter
app). The cycle stands here as an invoked act
(``gameright signal worktrees cycle``); standing it
up as a process, in either home, is the deployment's
act once the rider is ruled.
"""

from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from .envelope import make_event
from .statefold import norm_type

PREPARED = "worktree.prepared"
ASSIGNED = "worktree.assigned"
RELEASED = "worktree.released"
QUARANTINED = "worktree.quarantined"

_KIND_ACTIONS = {
    "worktree prepared": "prepared",
    "worktree assigned": "assigned",
    "worktree released": "released",
    "worktree quarantined": "quarantined",
}

#: The assignment lease's default: the claims system's
#: own two hours (GR #1460), sweep-proven there.
DEFAULT_LEASE_SECONDS = 7200.0

#: The pool's standing size per repo unless configured:
#: two prepared trees — one to hand out, one standing
#: ready behind it.
DEFAULT_POOL_SIZE = 2


@dataclass(frozen=True)
class PoolChange:
    """One pool movement an envelope effects: a tree
    prepared, assigned, released, or quarantined, at
    the moment and seq of the event that stated it."""

    action: str  # "prepared" | "assigned" | "released" | "quarantined"
    repo: str
    path: str
    branch: str = ""
    worker: str = ""
    desk: str = ""
    door: str = ""
    base: str = ""
    at: float = 0.0
    expires_at: float = 0.0
    seq: int = 0

    def as_dict(self) -> dict:
        return {
            "action": self.action,
            "repo": self.repo,
            "path": self.path,
            "branch": self.branch,
            "worker": self.worker,
            "desk": self.desk,
            "door": self.door,
            "base": self.base,
            "at": self.at,
            "expires_at": self.expires_at,
            "seq": self.seq,
        }


def pool_change(event: dict) -> PoolChange | None:
    """The pool movement one envelope effects, or None.

    Pure over the envelope dict: the same rules judge
    an event at append, at prime, and in a fold, so
    the three derivations are one derivation. An event
    effects a movement only when it names its tree
    (the refs' worktree path) and its repo.
    """
    action = _KIND_ACTIONS.get(norm_type(event.get("type")))
    if action is None:
        return None
    refs = event.get("refs") or {}
    path = str(refs.get("worktree") or "")
    repo = str(event.get("repo") or refs.get("repo") or "")
    if not path or not repo:
        return None
    at = event.get("occurred_at")
    expires = refs.get("expires_at")
    return PoolChange(
        action=action,
        repo=repo,
        path=path,
        branch=str(refs.get("branch") or ""),
        worker=str(event.get("worker") or ""),
        desk=str(event.get("sub_contact") or ""),
        door=str(refs.get("door") or ""),
        base=str(refs.get("base") or ""),
        at=float(at) if isinstance(at, (int, float)) else 0.0,
        expires_at=(float(expires)
                    if isinstance(expires, (int, float)) else 0.0),
    )


def apply_pool_change(c, change: PoolChange, seq: int) -> bool:
    """Apply one change to the standing_worktrees rows,
    in the caller's transaction (``c`` is the standing
    projection's DB shim). Returns whether standing
    changed.

    A prepared tree stands free unless a live
    assignment holds it — preparation never frees a
    held tree. An assignment takes a free tree; over
    another worker's live assignment it leaves the
    row — the first live hold stands, and the
    collision stands in the log. A release frees the
    tree its holder returns (a release naming no
    worker frees the tree it names: the reaper's
    release of an expired lease names the tree, and
    the lease's expiry is its authority). A quarantine
    strikes the row: the tree leaves the pool's record
    entirely.
    """
    row = c.one(
        "SELECT worker FROM standing_worktrees"
        " WHERE repo = ? AND path = ?",
        (change.repo, change.path),
    )
    if change.action == "prepared":
        if row is not None and str(row[0] or ""):
            return False
        c.exec(
            "INSERT INTO standing_worktrees"
            " (repo, path, branch, worker, desk, door, base,"
            " prepared_at, assigned_at, expires_at, seq)"
            " VALUES (?, ?, '', '', '', '', ?, ?, 0, 0, ?)"
            " ON CONFLICT (repo, path) DO UPDATE SET"
            " base = excluded.base,"
            " prepared_at = excluded.prepared_at,"
            " seq = excluded.seq",
            (change.repo, change.path, change.base,
             change.at, int(seq)),
        )
        return True
    if change.action == "assigned":
        if row is not None and str(row[0] or "") \
                and str(row[0]) != change.worker:
            return False
        c.exec(
            "INSERT INTO standing_worktrees"
            " (repo, path, branch, worker, desk, door, base,"
            " prepared_at, assigned_at, expires_at, seq)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?)"
            " ON CONFLICT (repo, path) DO UPDATE SET"
            " branch = excluded.branch, worker = excluded.worker,"
            " desk = excluded.desk, door = excluded.door,"
            " assigned_at = excluded.assigned_at,"
            " expires_at = excluded.expires_at,"
            " seq = excluded.seq",
            (
                change.repo, change.path, change.branch,
                change.worker, change.desk, change.door,
                change.base, change.at, change.expires_at,
                int(seq),
            ),
        )
        return True
    if change.action == "released":
        if row is None:
            return False
        if change.worker and str(row[0] or "") != change.worker:
            return False
        c.exec(
            "UPDATE standing_worktrees SET branch = '',"
            " worker = '', desk = '', door = '',"
            " assigned_at = 0, expires_at = 0, seq = ?"
            " WHERE repo = ? AND path = ?",
            (int(seq), change.repo, change.path),
        )
        return True
    if change.action == "quarantined":
        if row is None:
            return False
        c.exec(
            "DELETE FROM standing_worktrees"
            " WHERE repo = ? AND path = ?",
            (change.repo, change.path),
        )
        return True
    return False


def fold_pool(events) -> list[dict]:
    """The standing pool a whole event sequence
    derives, folded in seq order — the derivation as a
    pure read, for a store that stands no projection
    (the JSONL form) and for tests. ``events`` is an
    iterable of (seq, envelope dict) pairs or of
    envelope dicts alone. Returns rows in
    :func:`read_pool`' shape."""
    rows: dict[tuple[str, str], dict] = {}
    for item in events:
        if isinstance(item, tuple):
            seq, event = item
        else:
            seq, event = 0, item
        change = pool_change(event)
        if change is None:
            continue
        key = (change.repo, change.path)
        row = rows.get(key)
        if change.action == "prepared":
            if row is not None and row["worker"]:
                continue
            rows[key] = {
                "repo": change.repo, "path": change.path,
                "branch": "", "worker": "", "desk": "",
                "door": "", "base": change.base,
                "prepared_at": change.at, "assigned_at": 0.0,
                "expires_at": 0.0, "seq": int(seq),
            }
        elif change.action == "assigned":
            if row is not None and row["worker"] \
                    and row["worker"] != change.worker:
                continue
            if row is None:
                row = {
                    "repo": change.repo, "path": change.path,
                    "branch": "", "worker": "", "desk": "",
                    "door": "", "base": change.base,
                    "prepared_at": 0.0, "assigned_at": 0.0,
                    "expires_at": 0.0, "seq": int(seq),
                }
                rows[key] = row
            row.update({
                "branch": change.branch, "worker": change.worker,
                "desk": change.desk, "door": change.door,
                "assigned_at": change.at,
                "expires_at": change.expires_at, "seq": int(seq),
            })
        elif change.action == "released":
            if row is None:
                continue
            if change.worker and row["worker"] != change.worker:
                continue
            row.update({
                "branch": "", "worker": "", "desk": "",
                "door": "", "assigned_at": 0.0,
                "expires_at": 0.0, "seq": int(seq),
            })
        elif change.action == "quarantined":
            rows.pop(key, None)
    return [rows[key] for key in sorted(rows)]


def read_pool(c) -> list[dict]:
    """Every standing worktree row, as dicts — the
    derived read the board's surfaces compose (``c``
    is the standing projection's DB shim over the
    journal's database)."""
    rows = c.all(
        "SELECT repo, path, branch, worker, desk, door, base,"
        " prepared_at, assigned_at, expires_at, seq"
        " FROM standing_worktrees ORDER BY repo, path"
    )
    return [
        {
            "repo": str(r[0]),
            "path": str(r[1]),
            "branch": str(r[2]),
            "worker": str(r[3]),
            "desk": str(r[4]),
            "door": str(r[5]),
            "base": str(r[6]),
            "prepared_at": float(r[7] or 0),
            "assigned_at": float(r[8] or 0),
            "expires_at": float(r[9] or 0),
            "seq": int(r[10]),
        }
        for r in rows
    ]


# ----------------------------------------------------------------
# The pool's acts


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


class Pool:
    """The assignment system over one journal: its
    acts run the git substrate, verify their result,
    and journal what stands. The journal is the
    record; git's registry is read only to run the
    acts, never to answer what the pool holds."""

    def __init__(self, config: PoolConfig, journal):
        self.config = config
        self.journal = journal

    # -- the journal's side

    def _append(self, kind: str, now: float, pool: RepoPool,
                path: str, *, worker: str = "",
                desk: str = "", door: str = "",
                branch: str = "", base: str = "",
                expires_at: float = 0.0, reason: str = "",
                line: str = "") -> None:
        refs: dict = {"worktree": path}
        if branch:
            refs["branch"] = branch
        if base:
            refs["base"] = base
        if door:
            refs["door"] = door
        if expires_at:
            refs["expires_at"] = expires_at
        if reason:
            refs["reason"] = reason
        self.journal.append(make_event(
            kind, occurred_at=now, observed_at=now,
            provenance="reported",
            source_key=(
                f"worktreepool:{pool.repo}:{path}:{kind}:{now}"),
            source_record=refs,
            ingress="gameright", repo=pool.repo,
            worker=worker, sub_contact=desk, refs=refs,
            summary=f"{kind} {path}", line=line,
        ))

    def state(self, repo: str) -> list[dict]:
        return [
            row for row in self.journal.standing_worktrees()
            if row["repo"] == repo
        ]

    # -- the acts

    def prepare(self, repo: str, now: float) -> list[dict]:
        """Stand the repo's pool at its configured
        size: adopt the pool trees git's registry
        already holds (sync each, journal it), create
        the missing, quarantine any whose sync cannot
        be verified. Returns the acts taken."""
        pool = self.config.repo(repo)
        ops = WorktreeOps(pool)
        acts: list[dict] = []
        if not ops.fetch():
            raise PoolRefusal(
                f"the fetch of {repo}'s origin failed: "
                f"the pool does not prepare trees against "
                f"refs it could not refresh")
        base = ops.main_head()
        rows = {row["path"]: row for row in self.state(repo)}
        on_disk = ops.pool_trees()
        for path in on_disk:
            row = rows.get(path)
            if row is not None and row["worker"]:
                continue  # a held tree is not the pool's to reset
            if ops.sync(path):
                self._append(PREPARED, now, pool, path,
                             base=base)
                acts.append({"action": "prepared",
                             "path": path, "base": base})
            else:
                ops.remove_tree(path)
                self._append(
                    QUARANTINED, now, pool, path,
                    reason="a standing tree's reset could "
                           "not be verified at prepare")
                acts.append({"action": "quarantined",
                             "path": path})
        standing = len([
            row for row in self.state(repo)])
        n = 0
        while standing < pool.size:
            n += 1
            path = str(Path(pool.pool_root) / f"pool-{n}")
            if path in rows or path in on_disk:
                continue
            if not ops.add_tree(path, "origin/main"):
                raise PoolRefusal(
                    f"git would not add the pool tree at "
                    f"{path}: the pool stands short of "
                    f"its configured size")
            if ops.sync(path):
                self._append(PREPARED, now, pool, path,
                             base=base)
                acts.append({"action": "prepared",
                             "path": path, "base": base})
                standing += 1
            else:
                ops.remove_tree(path)
                self._append(
                    QUARANTINED, now, pool, path,
                    reason="a new tree's reset could not "
                           "be verified at prepare")
                break
        return acts

    def assign(self, repo: str, worker: str, branch: str,
               now: float, *, desk: str = "",
               door: str = "") -> dict:
        """Hand a prepared tree to a seating worker:
        the seat's branch created in the tree at its
        standing base, the assignment journaled with
        its lease. The surface seats itself — this act
        is the machinery under its claim, run by the
        surface's own process or the desk's wrapper on
        its behalf."""
        pool = self.config.repo(repo)
        if not worker or not branch:
            raise PoolRefusal(
                "an assignment names its worker and its "
                "branch: the tree is handed to a seat, on "
                "the seat's own branch")
        ops = WorktreeOps(pool)
        rows = self.state(repo)
        free = [row for row in rows if not row["worker"]]
        if not free:
            self.prepare(repo, now)
            rows = self.state(repo)
            free = [row for row in rows if not row["worker"]]
        if not free:
            raise PoolRefusal(
                f"no prepared tree stands free in "
                f"{repo}'s pool: every standing tree is "
                f"assigned — a seat waits for a release, "
                f"an expiry, or a larger configured pool")
        last_error = ""
        for row in sorted(free, key=lambda r: r["path"]):
            path = row["path"]
            if not ops.sync(path):
                ops.remove_tree(path)
                self._append(
                    QUARANTINED, now, pool, path,
                    reason="a free tree's reset could not "
                           "be verified at assignment")
                continue
            ok, why = ops.checkout_branch(path, branch)
            if not ok:
                raise PoolRefusal(why)
            expires = now + pool.lease_seconds
            self._append(
                ASSIGNED, now, pool, path, worker=worker,
                desk=desk, door=door, branch=branch,
                base=ops.head(path), expires_at=expires,
                line=f"{worker} takes a prepared tree "
                     f"for {branch}")
            return {
                "action": "assigned", "repo": repo,
                "path": path, "branch": branch,
                "worker": worker, "expires_at": expires,
            }
        raise PoolRefusal(
            f"every free tree in {repo}'s pool failed "
            f"its reset at assignment and stands "
            f"quarantined{': ' + last_error if last_error else ''}")

    def release(self, repo: str, now: float, *,
                worker: str = "", path: str = "",
                expired: bool = False) -> dict:
        """Return a tree to the pool: the reset act —
        the seat's branch deleted, the tree cleaned
        and back at origin/main, verified — and the
        release journaled. A tree whose reset cannot
        be verified is quarantined instead, and the
        refusal names it."""
        pool = self.config.repo(repo)
        ops = WorktreeOps(pool)
        rows = self.state(repo)
        held = [row for row in rows if row["worker"]]
        if path:
            held = [row for row in held
                    if row["path"] == path]
        if worker:
            held = [row for row in held
                    if row["worker"] == worker]
        if not held:
            raise PoolRefusal(
                f"no assigned tree in {repo}'s pool "
                f"matches: the release names the tree or "
                f"the worker holding it, and the journal "
                f"holds no such assignment")
        row = held[0]
        path = row["path"]
        branch = row["branch"]
        holder = row["worker"]
        reason = "lease expired" if expired else ""
        if not Path(path).exists() or not ops.sync(path):
            ops.remove_tree(path)
            self._append(
                QUARANTINED, now, pool, path,
                worker=holder, reason=(
                    "the returned tree's reset could not "
                    "be verified"
                    + ("; its lease had expired"
                       if expired else "")))
            raise PoolRefusal(
                f"the tree at {path} could not be reset "
                f"and verified: it stands quarantined, "
                f"out of the pool's record, and no "
                f"release stands for it")
        if branch:
            ops.delete_branch(branch)
        self._append(RELEASED, now, pool, path,
                     worker=holder, reason=reason)
        self._append(PREPARED, now, pool, path,
                     base=ops.main_head())
        return {"action": "released", "repo": repo,
                "path": path, "worker": holder}

    def cycle(self, repo: str, now: float) -> dict:
        """One pool cycle: reap the expired leases by
        the release act, then stand the pool back at
        its configured size. This is the act a standing
        process would run on its interval — which
        process, the placement rider decides (the
        module's account states it)."""
        pool = self.config.repo(repo)
        reaped: list[dict] = []
        refused: list[dict] = []
        for row in self.state(repo):
            if row["worker"] and row["expires_at"] \
                    and row["expires_at"] <= now:
                try:
                    reaped.append(self.release(
                        repo, now, path=row["path"],
                        expired=True))
                except PoolRefusal as refusal:
                    refused.append({"path": row["path"],
                                    "refusal": str(refusal)})
        prepared = self.prepare(repo, now)
        return {
            "repo": repo, "reaped": reaped,
            "refused": refused, "prepared": prepared,
            "standing": self.state(repo),
        }


def now_seconds() -> float:
    return time.time()
