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

The arming stands in the layer (GR #2884): the
pull request rows carry the armed standing the
write leg folds from every record that speaks it
(GR #2534), and this consumer reads it as a cheap
gate beside the served scope — a row standing
non-draft with no arming standing is not cranked
and no checkout is prepared for it, so the act's
unarmed stand-down is answered from the row, not
discovered per crank at the checkout's cost. The
gate's currency is the layer's: an arming no
record has spoken yet reads as no arming standing,
and the arming's own landing is a row movement —
the movement wakes this consumer and the ground
re-judges, so the arming alone now re-fires the
judgement the crank record's limit once priced
away. Where the layer states the arming and the
board has since dropped it, the crank runs and the
act's live board read stands the act down — the
act remains the final judge, the row the cheap
gate. An unarmed row whose head stands settled
red is the conjunction GR #2884 names: the
consumer states it once per ground in its cycle
record, in terms naming the owed act (the arming),
and the layer pictures the same conjunction as
the pr-unarmed-composition-owed condition — no
desk prices the consumer's silence as a skipped
fold again. A checkout the consumer cannot
prepare refuses in the open: the refusal is
stated on the pull request's face once per
ground, in this consumer's own name, so a refusal
repeating on the same ground stands where the
pull request's desk reads instead of repeating
in this process's log. And the cycle reaps: a
merged or closed pull request's compose checkout
is removed in the cycle its landing's own row
movement wakes, so no successor on the same
branch waits on a predecessor's scratch. The
crank record remains this process's memory; the
durable records are the statements and the layer,
as the act's design states them.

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
                 verdict=None, face_read=None, face_post=None,
                 reap=None):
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
        self._face_read_fn = face_read
        self._face_post_fn = face_post
        self._reap_fn = reap
        self._cranked: dict[int, str] = {}
        # The grounds this process has already
        # stated — the conjunction's, keyed as the
        # crank record is, and the preparation
        # refusals', whose durable dedupe is the
        # face statement itself (GR #2884).
        self._stated: dict[int, str] = {}
        self._prep_stated: dict[int, str] = {}

    def _act(self, notices, dead):
        result = ComposeResult(dead_letters=list(dead))
        rows = self._rows(
            "SELECT p.id, r.owner, r.name, p.number, p.head,"
            " p.draft, p.armed"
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
        self._reap(result)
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
        if row["draft"]:
            # The draft gate, on the act's own leg
            # order: a draft's arming is no standing,
            # and the act would stand it down unread.
            # A draft readied is a row movement, and
            # the movement re-judges.
            result.gated += 1
            return
        if row["armed"] is not True:
            # The arming gate (GR #2884): no arming
            # stands in the layer for this row, so
            # the act's trigger does not stand — no
            # checkout is prepared and no crank runs.
            # The standing is counted, and where the
            # head stands settled red it is stated
            # once per ground as the conjunction
            # whose owed act is the arming; the skip
            # is never marked, so an arming landing
            # in the layer re-judges on its own
            # movement.
            if verdict.get("state") == "red":
                if self._stated.get(int(row["id"])) \
                        == fingerprint:
                    result.deduped += 1
                else:
                    self._stated[int(row["id"])] = fingerprint
                    result.stated.append((
                        subject,
                        "stands unarmed with its head "
                        "settled red — the composition "
                        "runs only on an armed pull "
                        "request, so no composition has "
                        "run on this head and no fold "
                        "was skipped; the owed act is "
                        "the arming"))
            else:
                result.unarmed += 1
            return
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
            self._state_prep_refusal(
                result, row, subject, fingerprint,
                f"the checkout could not be prepared: {exc}")
            return
        answered, outcome = self._execute(repo, number, checkout)
        if not answered:
            result.refused.append((subject, outcome))
            return
        self._cranked[int(row["id"])] = fingerprint
        result.cranked.append((subject, outcome))

    # -- the preparation refusal's face statement --

    def _state_prep_refusal(self, result, row, subject,
                            fingerprint, reason):
        """A checkout-preparation refusal, stated on
        the pull request's face once per ground (GR
        #2884): the ground is the row's head and the
        tip it stood against, the marker is read
        before any post (the act's already-stated
        discipline, in the crank's hand), and a
        ground already stated — on the face, or in
        this process's record of what it stated —
        counts as stated in the cycle record, never
        as a fresh refusal repeating in the log. The
        ground stays unmarked in the crank record:
        the next movement retries the preparation,
        and a new ground states anew. A face the
        consumer cannot read or write leaves the
        refusal in the cycle record's refused form,
        unstated — the failure stands in the open,
        in the refusal's own entry."""
        ground = json.loads(fingerprint)
        head = str(ground.get("head") or "")
        tip = str(ground.get("tip") or "")
        marker = (f"Composition consumer (GR #2884) — "
                  f"head {head} at tip {tip}")
        key = int(row["id"])
        if self._prep_stated.get(key) == marker:
            result.deduped += 1
            return
        repo = f"{row['owner']}/{row['name']}"
        number = int(row["number"])
        try:
            bodies = self._face_read(repo, number)
        except Exception:
            bodies = None
        if bodies is not None and any(
                marker in body for body in bodies):
            self._prep_stated[key] = marker
            result.deduped += 1
            return
        text = "\n".join([
            f"**{marker}: the checkout could not be "
            "prepared.**",
            "",
            f"- the ground: {reason}",
            "",
            "The composition consumer prepares a "
            "checkout of this branch per standing "
            "ground; the preparation refused, so no "
            "composition was judged on this ground. "
            "The preparation is retried on the "
            "ground's next movement, and this "
            "statement stands once per ground — a "
            "refusal repeating on the same ground "
            "does not repeat here (GR #2884).",
        ])
        try:
            posted = bool(self._face_post(repo, number, text))
        except Exception:
            posted = False
        if not posted:
            result.refused.append((subject, reason))
            return
        self._prep_stated[key] = marker
        result.stated.append((
            subject,
            f"the checkout-preparation refusal stated "
            f"on the pull request's face: {reason}"))

    def _face_read(self, repo, number):
        if self._face_read_fn is not None:
            return self._face_read_fn(repo, number)
        code, out = _run(
            ["gh", "api",
             f"repos/{repo}/issues/{number}/comments"
             "?per_page=100"])
        if code:
            raise RuntimeError(f"gh api answered: {out}")
        return [str(comment.get("body") or "")
                for comment in json.loads(out)]

    def _face_post(self, repo, number, text):
        if self._face_post_fn is not None:
            return self._face_post_fn(repo, number, text)
        code, out = _run(
            ["gh", "api", "-X", "POST",
             f"repos/{repo}/issues/{number}/comments",
             "-f", f"body={text}"])
        if code:
            raise RuntimeError(f"gh api answered: {out}")
        return bool(json.loads(out).get("id"))

    # -- the reap (the landing's own course) --

    def _reap(self, result):
        """The cycle's closing act (GR #2884): the
        compose checkout of every served-repo pull
        request whose layer state no longer stands
        open is reaped, so a merged pull request's
        scratch never holds its branch against a
        successor. The states are read from the
        layer in this act (the judging transaction
        stands closed; the reap's read is its own),
        and a checkout whose number the layer holds
        no row for is left standing — no record, no
        act. A reap that refuses names itself in
        the cycle record and leaves the checkout
        standing for the next cycle."""
        slug = SERVED_REPO.replace("/", "-")
        if not self.checkout_root.exists():
            return
        works = sorted(
            path for path in self.checkout_root.iterdir()
            if path.is_dir()
            and path.name.startswith(f"{slug}-pr-"))
        if not works:
            return
        owner, name = SERVED_REPO.split("/", 1)
        states = {
            int(number): str(state)
            for number, state in self.db.execute(
                "SELECT p.number, p.state FROM pull_requests p"
                " JOIN repositories r"
                " ON r.id = p.repository_id"
                " WHERE r.owner = %s AND r.name = %s",
                (owner, name)).fetchall()}
        self.db.commit()
        for work in works:
            try:
                number = int(work.name.rsplit("-pr-", 1)[1])
            except (IndexError, ValueError):
                continue
            state = states.get(number)
            if state is None or state == "open":
                continue
            subject = f"{SERVED_REPO}#{number}"
            try:
                self._reap_one(work)
            except Exception as exc:
                result.refused.append((
                    subject,
                    f"the merged pull request's checkout "
                    f"could not be reaped: {exc}"))
                continue
            result.reaped.append((
                subject,
                f"the {state} pull request's compose "
                f"checkout reaped"))

    def _reap_one(self, work):
        if self._reap_fn is not None:
            return self._reap_fn(work)
        slug = SERVED_REPO.replace("/", "-")
        clone = self.checkout_root / slug
        if (clone / ".git").exists():
            code, out = _run(
                ["git", "worktree", "remove", "--force",
                 str(work)], cwd=clone)
            if code and work.exists():
                raise RuntimeError(
                    f"git worktree answered: {out}")
            _run(["git", "worktree", "prune"], cwd=clone)
        elif work.exists():
            import shutil
            shutil.rmtree(work)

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
