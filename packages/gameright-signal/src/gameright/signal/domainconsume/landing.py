from __future__ import annotations

"""The landing consumer (GR #2188): the standing
landing act's crank, in the CourseConsumer's form.

The act itself — `gameright watch land`, the
watcher's hands in `gameright.core.watchact` — judges
one PR from its board and lands it where it stands
settled green (the general form, widened on the
Author's word from the emergency lane's first
application). This consumer is only its crank: it
stands on the domain channel (a
check write moves a pull request row and fires its
notice there) and the wake channel, and on a wake it
re-reads the standing open pull request rows whole —
the rows are the ground, as the disposal consumer
reads its pile — gates each cheaply on the read
layer's own verdict (`domainread.pr_verdict`: settled
green on the row's standing head), and for each row
passing the gate executes the act command once per
standing ground.

The dedupe stands in two places, as the course's
does: this cycle's memory holds the ground it has
cranked (a row's head and judged check set, finger-
printed), so a burst of notices over one standing
green head cranks once; and the act's own statement
on the PR's face is the durable record — a consumer
restarted against a head it already cranked meets
the act's already-stated stand-down, and nothing is
written twice. A crank the command could not answer
— it could not be run, or it refused at its board
read — is not marked: the next cycle the ground's
movement wakes retries it, and the act's face dedupe
keeps the record clean meanwhile.

Placement is the deployment's: this consumer runs as
a runner beside the standing signal units, holding
the house's GitHub credentials (the act merges
through them), on its channels alone. It polls
nothing: a house with no green PR costs it one
re-read per wake, answered from the rows standing.
"""
import json
import subprocess

from .. import domainwake
from .notices import DOMAIN, WakeReread
from .results import LandingResult


def _run(argv, *, timeout=600):
    """One standing-tool invocation, answered whole:
    the process's exit and its combined output. A
    launch failure raises, and the caller names it."""
    proc = subprocess.run(
        argv, capture_output=True, text=True, timeout=timeout)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


class LandingConsumer(WakeReread):
    """The standing landing act's consumer: a wake on
    either channel, a re-read of the standing open PR
    rows, the layer verdict as the cheap gate, and the
    act command executed once per standing green
    ground."""

    CHANNELS = (domainwake.WAKE_CHANNEL, DOMAIN)

    CONNECTION_NAME = "consumer-landing"

    def __init__(self, listener_db, db, *, gameright="gameright",
                 state=None, sink=None, execute=None, verdict=None):
        super().__init__(listener_db, db)
        self.gameright = gameright
        self.state = state
        self.sink = sink
        self._execute_fn = execute
        if verdict is None:
            from ..domainread import pr_verdict
            verdict = pr_verdict
        self._verdict_fn = verdict
        self._cranked: dict[int, str] = {}

    def _act(self, notices, dead):
        result = LandingResult(dead_letters=list(dead))
        rows = self._rows(
            "SELECT p.id, r.owner, r.name, p.number, p.head"
            " FROM pull_requests p"
            " JOIN repositories r ON r.id = p.repository_id"
            " WHERE p.state = 'open' ORDER BY p.id")
        judged = []
        for row in rows:
            self._judge(result, row, judged)
        # The judging pass is the cycle's only standing
        # transaction: close it before any execution
        # runs. An execution is a subprocess act; left
        # open, the judging reads' locks stood across
        # the consumer's idle and executions alike, and
        # one such open transaction dammed the layer's
        # adoption whole (GR #2240).
        self.db.commit()
        for row, subject, fingerprint in judged:
            self._crank(result, row, subject, fingerprint)
        return result

    def _judge(self, result, row, judged):
        subject = (f"{row['owner']}/{row['name']}"
                   f"#{int(row['number'])}")
        verdict = self._verdict_fn(
            self.db, str(row["owner"]), str(row["name"]),
            int(row["number"]))
        if verdict.get("state") != "green":
            # The cheap gate: unsettled, red, or
            # unknown on the layer's own derivation —
            # the act is not summoned, and the row's
            # next movement wakes a fresh read.
            result.not_green += 1
            return
        fingerprint = json.dumps(
            {"head": str(row["head"] or ""),
             "checks": verdict.get("checks") or []},
            sort_keys=True, default=str)
        if self._cranked.get(int(row["id"])) == fingerprint:
            result.deduped += 1
            return
        judged.append((row, subject, fingerprint))

    def _crank(self, result, row, subject, fingerprint):
        answered, outcome = self._execute(
            f"{row['owner']}/{row['name']}", int(row["number"]))
        if not answered:
            result.refused.append((subject, outcome))
            return
        self._cranked[int(row["id"])] = fingerprint
        result.cranked.append((subject, outcome))

    def _execute(self, repo, number):
        if self._execute_fn is not None:
            return self._execute_fn(repo, number)
        argv = [self.gameright, "watch", "land",
                "--repo", repo, "--pr", str(number)]
        if self.state:
            argv += ["--state", str(self.state)]
        if self.sink:
            argv += ["--sink", str(self.sink)]
        try:
            code, out = _run(argv, timeout=900)
        except Exception as exc:
            return False, f"the act could not be run: {exc}"
        lines = [line for line in out.splitlines() if line.strip()]
        tail = lines[-1] if lines else "the act answered nothing"
        if code:
            return False, f"the act refused: {tail}"
        return True, tail
