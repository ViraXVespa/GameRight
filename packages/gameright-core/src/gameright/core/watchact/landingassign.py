from __future__ import annotations

"""The landing course's assignment performance
(DD #3131): the merge act run on the merged tree,
as the landing's second half and as the landing
consumer's post-merge leg.

The merge act itself — ``gameright doc changelog
land --merged``, over ``changelogland.land_merged``
and the one ordering (GR #2129) — already exists
and is the only assignment there is. What was
missing was an invoker whose act the merge is: the
composition perform carries the invocation for
composed landings, and every other path (the
standing landing act's own merge, GitHub
auto-merge, a surface's own merge) landed with no
one running it, so a seat's hand did, or the race
did. This module is the landing course's invoker,
in the composition consumer's checkout discipline:
a standing clone per repo under a checkout root, a
worktree stood at the tree being assigned, the
standing invocation run in it, and its mechanical
commit pushed to the base branch under a lease
naming the tree it was computed on — a base that
moved under the act refuses the push, and the
entries still standing versionless on the moved
tree are the post-merge leg's work, in landing
order, on its next cycle.

The outcome's forms: ``assigned`` (the invocation
numbered entries and the commit stands pushed),
``none`` (the merged tree carried no versionless
entry — composed landings stand here), ``stood-
down`` (the repo's derivation is not the merge
act's to assign — a pooled repo, whose assignment
is the pool assignment's own act, GR #2128), and
``refused`` (the ground named: the checkout could
not be prepared, the invocation refused, the push
refused). A refusal is never a silent swallow: the
caller states it where its course states its
outcomes.

The push's identity is the machinery's (GR #2815,
leg 2): where the deployment configures the
credential (``watchact.appcredential`` — the
gameright-signal App's installation token), the
performance's remote acts run under it and its
commits stand under the App's bot name; where the
deployment has not configured it, the performance
stands as it stood. A configured identity that
does not stand refuses the push by name — the
performance never borrows the host's credential
for an act the configuration names as the App's.
"""
import shutil
import subprocess
import sys
from pathlib import Path


def _run(argv, *, cwd=None, timeout=600):
    """One git or tool invocation, answered whole:
    the exit and the combined output. A launch
    failure raises, and the caller names it."""
    proc = subprocess.run(
        argv, cwd=cwd, capture_output=True, text=True,
        timeout=timeout)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def _tail(out: str) -> str:
    lines = [line for line in out.splitlines() if line.strip()]
    return lines[-1] if lines else "the invocation answered nothing"


def standing_program() -> list[str]:
    """The merge act's standing program: the running
    interpreter in module form —
    ``[sys.executable, "-m", "gameright"]``. Every
    standing invoker runs inside a process whose own
    environment carries the product (the estate
    serve, the landing command, the composition
    consumer), so the product resolves from that
    environment on any host. A console script beside
    the interpreter may not stand — the estate venv
    carries none — and the bare name against the
    host's PATH is another install's ground: on the
    estate it resolved to a foreign user install
    whose registry could not load, and every
    assignment died at the invocation (GR #3103)."""
    return [sys.executable, "-m", "gameright"]


def _program(gameright) -> list[str]:
    """A named program in argv form: nothing named
    rides the standing program; a single string is
    one word; a sequence is its words."""
    if gameright is None:
        return standing_program()
    if isinstance(gameright, str):
        return [gameright]
    return [str(word) for word in gameright]


def _ground(out: str) -> str:
    """A refusal's ground from the invocation's own
    answer: its problem lines, joined — the verdict
    line itself names nothing — or, where no problem
    line stands, the last line before it."""
    lines = [line.strip() for line in out.splitlines()
             if line.strip()]
    problems = [line for line in lines
                if not line.startswith("RESULT")]
    if problems:
        return "; ".join(problems)
    return _tail(out)


def _registered_worktree(clone, work, run) -> bool:
    """Whether a worktree registration names
    ``work``: the clone's own list, read in the act.
    A read that refuses answers as registered — the
    preparation's clearing hand never moves on a
    ground it could not read."""
    code, out = run(["git", "worktree", "list",
                     "--porcelain"], cwd=clone)
    if code:
        return True
    target = f"worktree {work}"
    return any(line.strip() == target
               for line in out.splitlines())


def prepare_merged_checkout(root, repo: str, base_ref: str,
                            tree_sha: str, *, run=None,
                            credential=None) -> Path:
    """Stand a clean worktree of ``repo``'s merged
    tree at ``tree_sha`` under ``root``: the standing
    clone fetched fresh, the worktree re-stood at the
    named tree. The re-stand is idempotent whole: a
    prior act's standing — a live registration, a
    locked one, an orphan directory at the path —
    is the preparation's own to clear, never a
    refusal. Raises with the ground on any step
    the ground refuses.

    Where ``credential`` stands — the machinery
    identity, configured by the deployment — the
    clone and the fetches run under it and the
    clone's commit author is the App's bot identity,
    so the act's one performance carries one identity
    whole. Where it is configured but its key does
    not stand, the preparation proceeds in the
    standing form and only the push refuses, by name
    (``default_assign``): a read is not the act the
    ruling scopes."""
    run = run or _run
    root = Path(root)
    slug = repo.replace("/", "-")
    clone = root / slug
    as_app = credential is not None and credential.standing()
    git_args = credential.git_args() if as_app else []

    def remote(argv, **kw):
        return run(["git", *git_args, *argv[1:]], **kw)

    if not (clone / ".git").exists():
        root.mkdir(parents=True, exist_ok=True)
        code, out = remote(
            ["git", "clone", f"https://github.com/{repo}.git",
             str(clone)], timeout=1200)
        if code:
            raise RuntimeError(f"git clone answered: {_tail(out)}")
        run(["git", "config", "user.name",
             "Marty (Muse for Vira)"], cwd=clone)
        run(["git", "config", "user.email",
             "muse@viraxvespa.local"], cwd=clone)
    if as_app:
        # The clone may predate the identity (the
        # standing clones stood under a person's
        # name): the author is re-stood on the App's
        # bot identity in every act the identity
        # stands in, so no assignment commit wears
        # the old name from a standing config.
        name, email = credential.bot_identity()
        run(["git", "config", "user.name", name], cwd=clone)
        run(["git", "config", "user.email", email], cwd=clone)
    code, out = remote(["git", "fetch", "origin", base_ref],
                       cwd=clone, timeout=1200)
    if code:
        raise RuntimeError(f"git fetch answered: {_tail(out)}")
    code, _ = run(["git", "rev-parse", "--verify", tree_sha],
                  cwd=clone)
    if code:
        # The named tree stands outside the base
        # ref's fetched history (a merge the ref has
        # not recorded): fetch the object itself.
        code, out = remote(["git", "fetch", "origin", tree_sha],
                           cwd=clone, timeout=1200)
        if code:
            raise RuntimeError(
                f"git fetch answered: {_tail(out)}")
    work = root / f"{slug}-merged"
    # The re-stand, idempotent whole (GR #2912): a
    # prior act's registration comes down however it
    # stands — a locked registration (an interrupted
    # add leaves it standing "initializing") refuses
    # a single --force, so the remove carries git's
    # own override for the locked case; prune clears
    # the registrations whose trees are gone; and a
    # path still standing with no registration naming
    # it is a crashed act's leavings — an orphan
    # directory — cleared here as the preparation's
    # own, because left standing it refuses the add
    # as "already exists" though no worktree stands
    # there. A registered path is never cleared by
    # this hand: the registration read is the guard.
    run(["git", "worktree", "remove", "--force", "--force",
         str(work)], cwd=clone)
    run(["git", "worktree", "prune"], cwd=clone)
    if work.exists() and not _registered_worktree(
            clone, work, run):
        if work.is_dir() and not work.is_symlink():
            shutil.rmtree(work)
        else:
            work.unlink()
    code, out = run(
        ["git", "worktree", "add", "--detach", str(work),
         tree_sha], cwd=clone)
    if code:
        raise RuntimeError(f"git worktree answered: {_tail(out)}")
    return work


def run_merge_act(checkout, *, gameright=None,
                  run=None) -> dict:
    """The standing invocation on the merged tree in
    ``checkout`` — the identical call the composition
    perform carries (its STEP_CHANGELOG): ``gameright
    doc changelog land --merged``, under the standing
    program where none is named. Reads the outcome
    from the invocation's own answer: its ``assign:``
    lines name the assignments, its refusal names the
    ground, and a pooled repo's refusal is the
    derivation's own stand-down, read as one."""
    run = run or _run
    code, out = run(
        [*_program(gameright),
         "doc", "changelog", "land", "--merged"],
        cwd=checkout, timeout=900)
    if code:
        if "derives pooled" in out:
            return {"form": "stood-down", "assigned": [],
                    "ground": _ground(out)}
        return {"form": "refused", "assigned": [],
                "ground": _ground(out)}
    assigned = []
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("assign: ") and " -> " in line:
            assigned.append(line.split(" -> ", 1)[1].strip())
    if assigned:
        return {"form": "assigned", "assigned": assigned,
                "ground": ""}
    return {"form": "none", "assigned": [], "ground": ""}


def default_assign(repo: str, base_ref: str, tree_sha: str,
                   *, checkout_root, gameright=None,
                   run=None, credential=None) -> dict:
    """Assign the merged tree's standing versionless
    entries, whole: prepare the checkout at
    ``tree_sha``, run the merge act in it, and — where
    the act numbered entries — push its mechanical
    commit to ``base_ref`` under a lease naming
    ``tree_sha``. The outcome carries the assigned
    entry names and, on a push, the assignment
    commit's sha. A push the moved base refuses is a
    refusal with the assignments named: the entries
    stand versionless on the moved tree, and the
    post-merge leg owns them from there.

    Where the deployment has configured the machinery
    identity (``credential``), the push is the App's
    act or no one's: a configured identity whose key
    does not stand refuses the push in the
    credential's own words, with the assignments
    named — the leg never pushes as the Author in a
    configured identity's place."""
    run = run or _run
    try:
        checkout = prepare_merged_checkout(
            checkout_root, repo, base_ref, tree_sha, run=run,
            credential=credential)
    except Exception as exc:
        return {"form": "refused", "assigned": [],
                "ground": "the merged checkout could not be "
                          f"prepared: {exc}"}
    outcome = run_merge_act(checkout, gameright=gameright, run=run)
    if outcome["form"] != "assigned":
        return outcome
    if credential is not None and not credential.standing():
        return {"form": "refused",
                "assigned": outcome["assigned"],
                "ground": credential.refusal_ground()
                + " — the entries stand versionless on "
                  "the moved tree, the post-merge leg's "
                  "work"}
    git_args = (credential.git_args()
                if credential is not None else [])
    code, out = run(
        ["git", *git_args, "push",
         f"--force-with-lease=refs/heads/{base_ref}:{tree_sha}",
         "origin", f"HEAD:refs/heads/{base_ref}"],
        cwd=checkout, timeout=900)
    if code:
        return {"form": "refused",
                "assigned": outcome["assigned"],
                "ground": "the assignment commit's push "
                          f"refused: {_ground(out)} — the "
                          "entries stand versionless on the "
                          "moved tree, the post-merge leg's "
                          "work"}
    code, out = run(["git", "rev-parse", "HEAD"], cwd=checkout)
    commit = out.strip().splitlines()[-1] if code == 0 and out \
        else ""
    return {**outcome, "commit": commit}
