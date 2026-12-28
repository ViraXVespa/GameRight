from __future__ import annotations

"""The composition consumer (DD #3095 slice 2;
GR #2511): the composition act's crank, standing
beside the LandingConsumer in its form.

The act itself — `gameright watch compose`, the
watcher's hands in `gameright.core.watchact` —
judges one DepthDriver PR from its board and, where
its landing composition is owed, performs it in a
checkout of the PR's branch and pushes the
composition to the branch. This consumer is only
its crank: it stands on the domain channel (a check
write moves a pull request row and fires its notice
there) and the wake channel, and on a wake it
re-reads the standing open pull request rows whole,
gates each cheaply on the act's served scope (the
DepthDriver repo — the five functions are that
repo's protocol's standing order), and for each row
passing the gate prepares a checkout of the PR's
branch in the CourseConsumer's form and executes
the act command once per standing ground.

The ground a crank answers is the row's head, the
main tip it stands against, and the row's standing
check set, fingerprinted together: main's every
move beneath an armed PR is a new ground and
re-fires the act, as the design stands — the
composition re-executes against the standing tip
until the merge takes the composed head. The
dedupe stands in two places, as the landing
consumer's does: this cycle's memory holds the
ground it has cranked, so a burst of notices over
one standing ground cranks once; and the act's own
statement on the PR's face is the durable record —
a consumer restarted against a ground it already
cranked meets the act's already-stated stand-down,
and nothing is written twice. A crank the command
could not answer — it could not be run, its board
read refused, or its push refused — is not marked:
the next cycle the ground's movement wakes retries
it, and the act's face dedupe keeps the record
clean meanwhile.

The form's limit stands stated, as the act's design
states it: the crank record is this process's
memory, and a ground the act answered by standing
down (unarmed, at its crank) leaves no face record
— a PR armed after its ground was cranked unarmed
is re-judged on the next movement of its head, its
tip, or its checks, not on the arming alone. The
domain layer carries no auto-merge column, so no
row read can carry the arming; the board stays loud
meanwhile, the uncomposed armed head reading red in
the landing contexts naming the composition owed.

Placement is the deployment's: this consumer runs
as a runner beside the standing signal units,
holding the checkout root and the house's GitHub
credentials (the act pushes through them), on its
channels alone. It polls nothing: a house with no
armed DepthDriver PR costs it one re-read per wake,
answered from the rows standing.
"""
import json
import subprocess
from pathlib import Path

from .. import domainwake
from .notices import DOMAIN, WakeReread
from .results import ComposeResult

#: The act's served scope (DD #3095's ruling): the
#: five functions are DepthDriver protocol's standing
#: order. Rows outside it are gated away here; the
#: act judges the same scope at its own face.
SERVED_REPO = "ViraXVespa/DepthDriver"


def _run(argv, *, cwd=None, timeout=600):
    """One standing-tool invocation, answered whole:
    the process's exit and its combined output. A
    launch failure raises, and the caller names it."""
    proc = subprocess.run(
        argv, cwd=cwd, capture_output=True, text=True,
        timeout=timeout)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


class CompositionConsumer(WakeReread):
    """The composition act's consumer: a wake on
    either channel, a re-read of the standing open PR
    rows, the served-scope gate, a checkout per
    crank, and the act command executed once per
    standing ground."""

    CHANNELS = (domainwake.WAKE_CHANNEL, DOMAIN)

    CONNECTION_NAME = "consumer-compose"

    def __init__(self, listener_db, db, *, checkout_root,
                 gameright="gameright", state=None, sink=None,
                 prepare=None, execute=None, tip=None,
                 verdict=None):
        super().__init__(listener_db, db)
        self.checkout_root = Path(checkout_root)
        self.gameright = gameright
        self.state = state
        self.sink = sink
        self._prepare_fn = prepare
        self._execute_fn = execute
        self._tip_fn = tip
        if verdict is None:
            from ..domainread import pr_verdict
            verdict = pr_verdict
        self._verdict_fn = verdict
        self._cranked: dict[int, str] = {}

    def _act(self, notices, dead):
        result = ComposeResult(dead_letters=list(dead))
        rows = self._rows(
            "SELECT p.id, r.owner, r.name, p.number, p.head"
            " FROM pull_requests p"
            " JOIN repositories r ON r.id = p.repository_id"
            " WHERE p.state = 'open' ORDER BY p.id")
        judged = []
        tips: dict[str, str] = {}
        for row in rows:
            self._judge(result, row, judged, tips)
        # The judging pass is the cycle's only standing
        # transaction: close it before any execution
        # runs (GR #2240's discipline, as the landing
        # consumer's stands).
        self.db.commit()
        for row, subject, fingerprint in judged:
            self._crank(result, row, subject, fingerprint)
        return result

    def _judge(self, result, row, judged, tips):
        repo = f"{row['owner']}/{row['name']}"
        subject = f"{repo}#{int(row['number'])}"
        if repo != SERVED_REPO:
            # The cheap gate: the act serves one
            # repo's landings. Another repo's rows are
            # not summoned, and their next movement
            # wakes a fresh read all the same.
            result.gated += 1
            return
        if repo not in tips:
            tips[repo] = self._tip(repo)
        verdict = self._verdict_fn(
            self.db, str(row["owner"]), str(row["name"]),
            int(row["number"]))
        fingerprint = json.dumps(
            {"head": str(row["head"] or ""),
             "tip": tips[repo],
             "checks": verdict.get("checks") or []},
            sort_keys=True, default=str)
        if self._cranked.get(int(row["id"])) == fingerprint:
            result.deduped += 1
            return
        judged.append((row, subject, fingerprint))

    def _tip(self, repo):
        if self._tip_fn is not None:
            return self._tip_fn(repo)
        code, out = _run(
            ["gh", "api", f"repos/{repo}/branches/main",
             "--jq", ".commit.sha"])
        if code:
            return ""
        lines = [line for line in out.splitlines() if line.strip()]
        return lines[-1].strip() if lines else ""

    def _crank(self, result, row, subject, fingerprint):
        repo = f"{row['owner']}/{row['name']}"
        number = int(row["number"])
        try:
            checkout = self._prepare(repo, number)
        except Exception as exc:
            result.refused.append(
                (subject,
                 f"the checkout could not be prepared: {exc}"))
            return
        answered, outcome = self._execute(repo, number, checkout)
        if not answered:
            result.refused.append((subject, outcome))
            return
        self._cranked[int(row["id"])] = fingerprint
        result.cranked.append((subject, outcome))

    # -- the checkout (the CourseConsumer's form) --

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

    # -- the act --

    def _execute(self, repo, number, checkout):
        if self._execute_fn is not None:
            return self._execute_fn(repo, number, checkout)
        argv = [self.gameright, "watch", "compose",
                "--repo", repo, "--pr", str(number),
                "--checkout", str(checkout)]
        if self.state:
            argv += ["--state", str(self.state)]
        if self.sink:
            argv += ["--sink", str(self.sink)]
        try:
            code, out = _run(argv, timeout=3600)
        except Exception as exc:
            return False, f"the act could not be run: {exc}"
        lines = [line for line in out.splitlines() if line.strip()]
        tail = lines[-1] if lines else "the act answered nothing"
        if code:
            return False, f"the act refused: {tail}"
        return True, tail
