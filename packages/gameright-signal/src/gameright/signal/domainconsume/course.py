from __future__ import annotations

"""- **The course consumer — GR #1976's standing
  crank.** The reconciler's pass derives a stale PR
  as a standing condition and fires it once through
  the wake fabric; this consumer is the firing's act.
  It stands on the wake channel, and on a wake it
  re-reads the undisposed stale-course rows standing
  in ``wake_entries`` — the rows are the ground, as
  the reconciler's cycle reads standing state rather
  than the notices' contents — and for each one it
  prepares a checkout of the pull request's branch
  and executes the already-built course,
  ``gameright watch reconcile-course`` (GR #1929),
  which reads the board, speciates the red, and on a
  whole staleness read carries the PR to a
  regenerated, re-banked head, recording every act
  on the PR's face. The consumer adds no course of
  its own and no speciation: the course is the act;
  the consumer is only its crank.

  The checkout is a crank surface, re-prepared fresh
  per firing: a standing clone per repository under
  the deployment's checkout root, and a worktree of
  the PR's branch per firing, removed and re-added
  from the fetched branch so a stopped course's
  unpushed scratch never carries into the next
  crank. Nothing in the checkout is a record — the
  record is the PR's face, where the course writes
  it, and the wake row's disposition, where this
  consumer writes its own.

  The disposition follows the course's own answer.
  A course that stood and answered — it acted, or it
  stopped at its flag or its speciation with the
  stop recorded on the PR's face — ends the wake
  **acted**: the machinery the wake existed to crank
  was cranked. A course that could not run — the
  checkout unpreparable, the command unlaunched, the
  run timed out, or the course's own refusal that it
  could not read the board — ends the wake **no-act**
  with the refusal as its reason, so the failure
  stands on the record and the PR's next movement
  fires a new instance against it.

  Placement is the deployment's: this consumer runs
  as a runner beside the standing signal units,
  holding the checkout root and the house's GitHub
  credentials, on the wake channel alone. It polls
  nothing: the wake channel is its only trigger, and
  a house with no stale PR costs it one re-read per
  unrelated wake, answered from the rows standing.
"""
import subprocess
from pathlib import Path

from .. import domainwake
from .notices import WakeReread
from .results import CourseResult


def _run(argv, *, cwd=None, timeout=600):
    """One standing-tool invocation, answered whole:
    the process's exit and its combined output. A
    launch failure raises, and the caller names it."""
    proc = subprocess.run(
        argv, cwd=cwd, capture_output=True, text=True,
        timeout=timeout)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


class CourseConsumer(WakeReread):
    """The stale-course firing's consumer: a wake on
    the wake channel, a checkout per firing, the
    standing course executed, the wake row disposed
    by the course's own answer."""

    CHANNELS = (domainwake.WAKE_CHANNEL,)

    CONNECTION_NAME = "consumer-course"

    def __init__(self, listener_db, db, *, checkout_root,
                 gameright="gameright", state=None, sink=None,
                 prepare=None, execute=None):
        super().__init__(listener_db, db)
        self.checkout_root = Path(checkout_root)
        self.gameright = gameright
        self.state = state
        self.sink = sink
        self._prepare_fn = prepare
        self._execute_fn = execute

    def _act(self, notices, dead):
        result = CourseResult(dead_letters=list(dead))
        rows = self._rows(
            "SELECT id, subject FROM wake_entries"
            " WHERE kind = %s AND disposition IS NULL"
            " AND refs ->> 'condition' = 'stale-course'"
            " ORDER BY id",
            (domainwake.KIND_STANDING_CONDITION,))
        # The read stands whole in memory; its
        # transaction closes here, before the cranks'
        # long work (GR #2210): a crank prepares a
        # checkout and runs a course — minutes of work
        # the read's share locks must not span. Each
        # crank's disposition is dispose_wake's own
        # transaction, so nothing the cranks write
        # rides the read's.
        self.db.commit()
        for row in rows:
            self._crank(result, row)
        return result

    def _crank(self, result, row):
        subject = str(row["subject"])
        repo, _, number_text = subject.rpartition("#")
        try:
            number = int(number_text)
        except ValueError:
            self._refuse(
                result, row,
                f"the wake's subject names no pull request"
                f" number: {subject!r}")
            return
        try:
            checkout = self._prepare(repo, number)
        except Exception as exc:
            self._refuse(
                result, row,
                f"the checkout could not be prepared: {exc}")
            return
        answered, outcome = self._execute(repo, number, checkout)
        if not answered:
            self._refuse(result, row, outcome)
            return
        domainwake.dispose_wake(self.db, int(row["id"]), "acted")
        result.cranked.append(subject)

    def _refuse(self, result, row, reason):
        domainwake.dispose_wake(
            self.db, int(row["id"]), "no-act", reason=reason)
        result.refused.append((str(row["subject"]), reason))

    # -- the checkout --

    def _prepare(self, repo, number):
        if self._prepare_fn is not None:
            return self._prepare_fn(repo, number)
        slug = repo.replace("/", "-")
        clone = self.checkout_root / slug
        if not (clone / ".git").exists():
            self.checkout_root.mkdir(parents=True, exist_ok=True)
            code, out = _run(
                ["git", "clone",
                 f"https://github.com/{repo}.git", str(clone)],
                timeout=1200)
            if code:
                raise RuntimeError(f"git clone answered: {out}")
            _run(["git", "config", "user.name",
                  "Marty (Muse for Vira)"], cwd=clone)
            _run(["git", "config", "user.email",
                  "muse@viraxvespa.local"], cwd=clone)
        code, out = _run(
            ["gh", "pr", "view", str(number), "--repo", repo,
             "--json", "headRefName", "--jq", ".headRefName"])
        branch = out.splitlines()[-1].strip() if out else ""
        if code or not branch:
            raise RuntimeError(
                f"the PR's head branch could not be read: {out}")
        code, out = _run(
            ["git", "fetch", "origin", branch], cwd=clone,
            timeout=1200)
        if code:
            raise RuntimeError(f"git fetch answered: {out}")
        work = self.checkout_root / f"{slug}-pr-{number}"
        _run(["git", "worktree", "remove", "--force", str(work)],
             cwd=clone)
        _run(["git", "worktree", "prune"], cwd=clone)
        _run(["git", "branch", "-f", branch, f"origin/{branch}"],
             cwd=clone)
        code, out = _run(
            ["git", "worktree", "add", str(work), branch],
            cwd=clone)
        if code:
            raise RuntimeError(f"git worktree answered: {out}")
        return work

    # -- the course --

    def _execute(self, repo, number, checkout):
        if self._execute_fn is not None:
            return self._execute_fn(repo, number, checkout)
        argv = [self.gameright, "watch", "reconcile-course",
                "--repo", repo, "--pr", str(number),
                "--checkout", str(checkout)]
        if self.state:
            argv += ["--state", str(self.state)]
        if self.sink:
            argv += ["--sink", str(self.sink)]
        try:
            code, out = _run(argv, timeout=3600)
        except Exception as exc:
            return False, f"the course could not be run: {exc}"
        lines = [line for line in out.splitlines() if line.strip()]
        tail = lines[-1] if lines else "the course answered nothing"
        if code:
            return False, f"the course refused: {tail}"
        return True, tail
