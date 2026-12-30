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

The cycle's first act is the post-merge leg (DD
#3131): before any landing is judged, each repo
standing in the layer has its merged tree read for
versionless changelog entries — the landings no
consumer drove (GitHub auto-merge, a surface's own
merge) — and the identical merge act the landing
act runs in-course is run over that tree, in
landing order, through the one performance
(``gameright.core.watchact.landingassign``). A
versionless entry standing in a merged tree is
this leg's work item, never a seat's red to cure by
hand. The leg's ground per repo is its base
branch's standing tip, fingerprinted in this
process's memory as the cranks' grounds are: a
tree that has not moved since the leg answered it
is not re-read, and a refusal is unmarked, retried
on the tree's next movement. Where no checkout root
stands in the consumer's configuration the leg
stands down by name, once per repo per process —
the deployment's configuration is where the root
stands.

Placement is the deployment's: this consumer runs as
a runner beside the standing signal units, holding
the house's GitHub credentials (the act merges
through them), on its channels alone. It polls
nothing: a house with no green PR costs it one
re-read per wake, answered from the rows standing.

The judging pass also carries GR #2535's lag cure
(GR #2926): a judged-green row whose settlement
stands past the read layer's lag bound is re-read
live once and the board's record landed through the
write side's guarded upsert before the crank is
weighed, because a pull request whose landing is the
last thing that happens to it gets no further verdict
read to cure it by. The cure degrades to the record's
own word — a failed live read or a refused landing
leaves the row exactly as it stood.
"""
import json
import subprocess
import time
from pathlib import Path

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
    either channel, the post-merge assignment leg
    over the standing repos' merged trees (DD #3131),
    a re-read of the standing open PR rows, the layer
    verdict as the cheap gate, and the act command
    executed once per standing green ground."""

    CHANNELS = (domainwake.WAKE_CHANNEL, DOMAIN)

    CONNECTION_NAME = "consumer-landing"

    def __init__(self, listener_db, db, *, gameright="gameright",
                 state=None, sink=None, execute=None, verdict=None,
                 checkout_root=None, assign=None, ground=None,
                 app_key=None, app_id=None, pull_read=None):
        super().__init__(listener_db, db)
        self.gameright = gameright
        self.state = state
        self.sink = sink
        self._execute_fn = execute
        if verdict is None:
            from ..domainread import pr_verdict
            verdict = pr_verdict
        self._verdict_fn = verdict
        self._pull_read_fn = pull_read
        self._cranked: dict[int, str] = {}
        self.checkout_root = (Path(checkout_root)
                              if checkout_root else None)
        self._assign_fn = assign
        self._ground_fn = ground
        # The post-merge leg's machinery identity
        # (GR #2815, leg 2): the deployment names the
        # App key's path and the App's ID, or neither.
        # Both standing, the leg's assignment
        # performance runs under the App's credential;
        # the key's path standing without the key
        # itself, the push refuses by name in the
        # performance's own words.
        self._app_key = app_key
        self._app_id = app_id
        self._leg_ground: dict[str, str] = {}
        self._leg_down: set[str] = set()

    def _act(self, notices, dead):
        result = LandingResult(dead_letters=list(dead))
        self._assignment_leg(result)
        rows = self._rows(
            "SELECT p.id, r.owner, r.name, p.number, p.head"
            " FROM pull_requests p"
            " JOIN repositories r ON r.id = p.repository_id"
            " WHERE p.state = 'open' ORDER BY p.id")
        judged = []
        lagging = []
        for row in rows:
            self._judge(result, row, judged, lagging)
        # The judging pass is the cycle's only standing
        # transaction: close it before any execution
        # runs. An execution is a subprocess act; left
        # open, the judging reads' locks stood across
        # the consumer's idle and executions alike, and
        # one such open transaction dammed the layer's
        # adoption whole (GR #2240).
        self.db.commit()
        for row, subject, fingerprint, verdict in judged:
            proceed, fingerprint = self._cure_lag(
                result, row, subject, fingerprint, verdict)
            if proceed:
                self._crank(result, row, subject, fingerprint)
        for row, subject, verdict in lagging:
            self._cure_lag(
                result, row, subject, None, verdict,
                crank=False)
        return result

    # -- the post-merge leg (DD #3131) --

    def _assignment_leg(self, result):
        """The cycle's first act: every repo standing
        in the layer has its merged tree read for the
        merge act's outstanding assignments, before
        any landing is judged against that tree. The
        repo read is the cycle's first transaction and
        closes before any assignment runs (GR #2240's
        discipline, as the judging pass's stands)."""
        rows = self._rows(
            "SELECT DISTINCT r.owner, r.name"
            " FROM repositories r"
            " JOIN pull_requests p ON p.repository_id = r.id"
            " ORDER BY r.owner, r.name")
        self.db.commit()
        for row in rows:
            self._assign_repo(
                result, f"{row['owner']}/{row['name']}")

    def _assign_repo(self, result, repo):
        if self.checkout_root is None:
            if repo not in self._leg_down:
                self._leg_down.add(repo)
                result.assignment_refused.append((
                    repo,
                    "the post-merge leg stands down: no "
                    "checkout root stands in this consumer's "
                    "configuration — the deployment's "
                    "configuration is where the root stands"))
            return
        try:
            base_ref, tip = self._ground(repo)
        except Exception as exc:
            result.assignment_refused.append(
                (repo, f"the leg's ground could not be "
                       f"read: {exc}"))
            return
        if self._leg_ground.get(repo) == tip:
            return
        try:
            outcome = self._assign(repo, base_ref, tip)
        except Exception as exc:
            # One repo's bad tree never dams the cycle
            # behind it: the refusal is recorded
            # unmarked, as a returned refusal is.
            result.assignment_refused.append(
                (repo, f"the merge act could not be "
                       f"run: {exc}"))
            return
        form = outcome.get("form", "")
        if form == "refused":
            result.assignment_refused.append(
                (repo, str(outcome.get("ground", ""))))
            return
        self._leg_ground[repo] = tip
        if form == "assigned":
            text = ("assigned "
                    + ", ".join(outcome.get("assigned") or [])
                    + " on the merged tree")
            if outcome.get("commit"):
                text += f" at {outcome['commit']}"
        elif form == "stood-down":
            text = f"stood down: {outcome.get('ground', '')}"
        else:
            text = "no versionless entry stands in the pool"
        result.assigned.append((repo, text))

    def _ground(self, repo):
        """The leg's ground for one repo: its base
        branch (the repo's default) and that branch's
        standing tip, read through the house's GitHub
        access. A read that refuses raises, and the
        leg names the ground unreadable."""
        if self._ground_fn is not None:
            return self._ground_fn(repo)
        code, out = _run(
            ["gh", "api", f"repos/{repo}",
             "--jq", ".default_branch"])
        lines = [line for line in out.splitlines() if line.strip()]
        if code or not lines:
            raise RuntimeError(
                f"the repo's default branch could not be "
                f"read: {out}")
        base_ref = lines[-1].strip()
        code, out = _run(
            ["gh", "api", f"repos/{repo}/branches/{base_ref}",
             "--jq", ".commit.sha"])
        lines = [line for line in out.splitlines() if line.strip()]
        if code or not lines:
            raise RuntimeError(
                f"the base branch's tip could not be read: "
                f"{out}")
        return base_ref, lines[-1].strip()

    def _assign(self, repo, base_ref, tip):
        if self._assign_fn is not None:
            return self._assign_fn(repo, base_ref, tip)
        from gameright.core.watchact.landingassign import (
            default_assign,
        )
        credential = None
        if self._app_key is not None:
            from gameright.core.watchact.appcredential import (
                AppCredential,
            )
            credential = AppCredential(self._app_key, self._app_id)
        return default_assign(
            repo, base_ref, tip,
            checkout_root=self.checkout_root,
            gameright=self.gameright,
            credential=credential)

    def _judge(self, result, row, judged, lagging):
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
            # A deduped row is never re-cranked, but
            # the lag cure still reads it (GR #2926):
            # a landing by another hand leaves the
            # fingerprint unchanged, so without this
            # the row's stale standing could never be
            # cured while this consumer stands.
            from ..domainread import state_stale
            if verdict.get("pr_state") == "open" and \
                    state_stale(verdict.get("checks") or [],
                                time.time()):
                lagging.append((row, subject, verdict))
            return
        judged.append((row, subject, fingerprint, verdict))

    def _cure_lag(self, result, row, subject, fingerprint,
                  verdict, *, crank=True):
        """GR #2535's lag cure, standing in the cycle
        (GR #2926): a judged-green row whose settlement
        stands past the read layer's lag bound is
        re-read live once and the board's record landed
        through the write side's guarded upsert, in the
        cure's own transaction in the execution phase.
        A row the cured record no longer stands open is
        counted as cured and never cranked; a row still
        standing open and green proceeds to the crank on
        its re-judged fingerprint, where a crank stands
        for it at all. A failed live read or a refused
        landing leaves the row exactly as it stood —
        the cure degrades to the record's own word,
        never a fabricated one. Returns whether the
        crank proceeds, and on which fingerprint."""
        from ..domainread import state_stale
        if verdict.get("pr_state") != "open":
            return crank, fingerprint
        if not state_stale(verdict.get("checks") or [],
                           time.time()):
            return crank, fingerprint
        repo = f"{row['owner']}/{row['name']}"
        number = int(row["number"])
        record = self._pull_read(repo, number)
        if record is None:
            return crank, fingerprint
        from ..domainwrite import DomainWriter
        landed = DomainWriter(self.db).land_derived_pull(
            repo, number, record, time.time())
        if not landed:
            return crank, fingerprint
        cured = self._verdict_fn(
            self.db, str(row["owner"]), str(row["name"]),
            number)
        if cured.get("pr_state") == "open":
            if cured.get("state") != "green":
                if crank:
                    result.not_green += 1
                return False, fingerprint
            if not crank:
                return False, fingerprint
            return True, json.dumps(
                {"head": str(row["head"] or ""),
                 "checks": cured.get("checks") or []},
                sort_keys=True, default=str)
        result.cured.append((
            subject,
            f"the row stood open past the lag bound on a "
            f"settled green verdict; the live record "
            f"landed it {cured.get('pr_state')}"))
        return False, fingerprint

    def _pull_read(self, repo, number):
        """One pull request's record, read live through
        the standing live route (the host's GitHub
        access): the record the write side's upsert
        consumes whole. A failed read answers None —
        the cure degrades to the record's own word."""
        if self._pull_read_fn is not None:
            return self._pull_read_fn(repo, number)
        from ..github_live import GhCliSource
        return GhCliSource().pull_for(repo, number)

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
        if self.checkout_root is not None:
            argv += ["--checkout-root", str(self.checkout_root)]
        try:
            code, out = _run(argv, timeout=900)
        except Exception as exc:
            return False, f"the act could not be run: {exc}"
        lines = [line for line in out.splitlines() if line.strip()]
        tail = lines[-1] if lines else "the act answered nothing"
        if code:
            return False, f"the act refused: {tail}"
        return True, tail
