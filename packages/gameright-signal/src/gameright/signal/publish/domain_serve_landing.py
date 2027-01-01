from __future__ import annotations

import json
import subprocess
import threading
import time
from pathlib import Path

from .. import domainwake
from ..domainconsume.results import LandingResult
from ..domainwrite import DOMAIN_CHANNEL
from .domain_serve_ear import dict_rows, start_ear


def _run(argv, *, timeout=600):
    """One standing-tool invocation, answered whole:
    the process's exit and its combined output. A
    launch failure raises, and the caller names it."""
    proc = subprocess.run(
        argv, capture_output=True, text=True, timeout=timeout)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


class DomainServeLanding:
    """The landing cycle in the serve's estate
    (GR #3040, leg 7 — the landing consumer's cycle,
    GR #2188, re-homed on the Author's ruling: the
    landed consumer class deleted, its cycle
    implemented beside the database).

    The act itself — the standing landing act in
    ``gameright.core.watchact``, judging one PR from
    its board and landing it where it stands settled
    green — is unchanged. What the consumer carried
    was only its crank, and the crank's VM form was a
    subprocess: ``gameright watch land``, whose 900s
    run stood between the cycle and the act. That
    dependency dies with the consumer: the estate
    cycle calls the act in-process
    (``landingact.run_land`` over its board, in
    ``land_command``'s own course — the registration
    read from the estate's watch state, the events
    appended to the estate's sink), and the act's
    answer is composed in the command's words.

    The cycle is the consumer's, whole: it stands on
    the wake and domain channels — the notices are
    only the trigger — and on a wake it runs the
    post-merge leg first (DD #3131: each repo standing
    in the layer has its merged tree read for
    versionless changelog entries, and the identical
    merge act the landing act runs in-course is run
    over that tree, in landing order, through the one
    performance, ``landingassign.default_assign``),
    then re-reads the standing open pull request rows
    whole, gates each cheaply on the read layer's own
    verdict (``domainread.pr_verdict``: settled green
    on the row's standing head), and for each row
    passing the gate executes the act once per
    standing ground. The dedupe stands in two places,
    as the consumer's did: this cycle's memory holds
    the ground it has cranked (a row's head and judged
    check set, fingerprinted), and the act's own
    statement on the PR's face is the durable record.
    A crank the act could not answer is not marked:
    the next cycle the ground's movement wakes retries
    it. The judging pass also carries GR #2535's lag
    cure (GR #2926), in its standing form.

    The estate's configuration stands in the estate's
    directory (``_estate_dir``, the deployment
    directory the serve stands in, named at the
    serve's start), in the deployment runner's file
    names' estate forms: the watch state at
    ``landing-watch.json``, the events sink at
    ``landing-events.jsonl``, the post-merge leg's
    checkouts under ``landing-checkouts``, and the
    leg's machinery identity (GR #2815, leg 2) as the
    pair ``landing-app.json`` (the App's ID) and
    ``landing-app.pem`` (its key) — the runner's pair
    under the estate's own names, the runner's file
    name for the first standing taken on this host by
    the surfaces registry's own file. Both standing,
    the leg's assignment performance runs under the
    App's credential; the key's path standing without
    the key itself, the push refuses by name in the
    performance's own words; neither standing, the
    leg is not configured and the cycle stands as it
    stood before the identity was built. Where no
    estate directory stands (a serve constructed
    without one), no checkout root stands in the
    cycle's configuration and the leg stands down by
    name, once per repo per process — the
    deployment's configuration is where the root
    stands, as the consumer's form stated it.

    The cycle's refusals stand as rows (GR #3104):
    the ear drops every cycle's composed result, so
    a refusal standing in no row stands in no record
    — the post-merge leg's refused push stood so
    until this record stood (GR #3111). Each refusal
    the cycle composes — the leg's, on the standing
    it refused on, and the crank's, on its judged
    fingerprint — is written to ``landing_refusals``
    at the moment it stands, in its own locked
    transaction, one row per standing with its
    ground current. The cycle's acts need no row:
    a crank's statement stands on the PR's face, a
    landed assignment on the repo's main, a cure in
    the layer's landed row — the record carries
    exactly what no other record carries.

    The estate's mapping of the consumer's discipline:
    the cycle's layer acts run on the serve's write
    connection under the write lock, where the
    consumer's acting connection stood — and the lock
    stands where the consumer's transactions stood.
    The judging pass is one locked read, closed
    before any execution runs (GR #2240: an execution
    is an outside act and must not hold the judging
    read's locks across its run); the post-merge
    leg's repo read likewise closes before any
    assignment runs; the lag cure's guarded upsert
    takes the lock for its own transaction alone. The
    outside acts — the leg's ground reads and
    assignment performances, the cure's live read, the
    crank itself — run unlocked, as the consumer's
    subprocesses ran outside its connection. The ear
    is the estate's (domain_serve_ear): its own
    connection, the stand-up re-read at its stand, no
    cadence under it."""

    # -- the estate's configuration --

    def _landing_memory(self):
        """The cycle's standing memory, held on the
        serve: the grounds this process has cranked,
        the post-merge leg's per-repo tree marks, and
        the repos the leg has stood down by name —
        the consumer's per-process memory, in the
        estate's keeping."""
        memory = getattr(self, "_landing_cycle_memory", None)
        if memory is None:
            memory = {"cranked": {}, "leg_ground": {},
                      "leg_down": set()}
            self._landing_cycle_memory = memory
        return memory

    def _landing_configuration(self):
        """The cycle's configuration, read from the
        estate's directory in its standing form: the
        watch state and sink the crank performs over,
        the post-merge leg's checkout root, the merge
        act's program (the invoker's standing program —
        the serve's own interpreter in module form:
        the serve's environment carries the product,
        where a console script beside the interpreter
        may not stand and the bare name is another
        install's ground, GR #3103), and the machinery
        identity's pair where the deployment names
        it."""
        from gameright.core.watchact.landingassign import (
            standing_program,
        )
        estate = getattr(self, "_estate_dir", None)
        config = {
            "state": None, "sink": None, "checkout_root": None,
            "gameright": standing_program(),
            "app_key": None, "app_id": None,
        }
        if estate is None:
            return config
        estate = Path(estate)
        config["state"] = str(estate / "landing-watch.json")
        config["sink"] = str(estate / "landing-events.jsonl")
        config["checkout_root"] = str(estate / "landing-checkouts")
        app_config = estate / "landing-app.json"
        if app_config.is_file():
            try:
                record = json.loads(
                    app_config.read_text(encoding="utf-8"))
                config["app_key"] = str(estate / "landing-app.pem")
                config["app_id"] = str(record["app_id"])
            except Exception:
                # The configuration unreadable, the leg
                # stands unconfigured until it reads
                # whole — the runner's form, in the
                # estate's keeping.
                config["app_key"] = None
                config["app_id"] = None
        return config

    # -- the cycle --

    def derive_landing_cycle(self, *, execute=None, verdict=None,
                             assign=None, ground=None,
                             pull_read=None) -> LandingResult:
        """One landing cycle: the post-merge leg over
        the standing repos' merged trees, the judging
        pass over the standing open rows, the lag
        cure, and one crank per standing green ground.
        The seams are the consumer's — the suite's
        injected performances in its specimens' form;
        the standing cycle rides the estate's own.
        Returns the cycle's record."""
        if verdict is None:
            from ..domainread import pr_verdict
            verdict = pr_verdict
        config = self._landing_configuration()
        result = LandingResult()
        self._assignment_leg(
            result, config, assign=assign, ground=ground)
        with self._write_lock:
            rows = dict_rows(
                self._write_db,
                "SELECT p.id, r.owner, r.name, p.number, p.head"
                " FROM pull_requests p"
                " JOIN repositories r ON r.id = p.repository_id"
                " WHERE p.state = 'open' ORDER BY p.id")
            judged = []
            lagging = []
            for row in rows:
                self._judge(
                    result, row, judged, lagging,
                    verdict=verdict)
            # The judging pass is the cycle's only
            # standing transaction: close it before any
            # execution runs (GR #2240 — as the
            # consumer's pass closed over its acting
            # connection, this one closes over the
            # serve's write connection, and the write
            # lock is released with it).
            self._write_db.commit()
        for row, subject, fingerprint, row_verdict in judged:
            proceed, fingerprint = self._cure_lag(
                result, row, subject, fingerprint, row_verdict,
                verdict_fn=verdict, pull_read=pull_read)
            if proceed:
                self._crank(
                    result, row, subject, fingerprint,
                    config, execute=execute)
        for row, subject, row_verdict in lagging:
            self._cure_lag(
                result, row, subject, None, row_verdict,
                verdict_fn=verdict, pull_read=pull_read,
                crank=False)
        return result

    # -- the post-merge leg (DD #3131) --

    def _assignment_leg(self, result, config, *, assign, ground):
        """The cycle's first act: every repo standing
        in the layer has its merged tree read for the
        merge act's outstanding assignments, before
        any landing is judged against that tree. The
        repo read is the cycle's first transaction and
        closes before any assignment runs (GR #2240's
        discipline, as the judging pass's stands)."""
        with self._write_lock:
            rows = dict_rows(
                self._write_db,
                "SELECT DISTINCT r.owner, r.name"
                " FROM repositories r"
                " JOIN pull_requests p ON p.repository_id = r.id"
                " ORDER BY r.owner, r.name")
            self._write_db.commit()
        for row in rows:
            self._assign_repo(
                result, f"{row['owner']}/{row['name']}",
                config, assign=assign, ground=ground)

    def _recorded(self, kind, subject, standing, ground):
        """One refusal's record (GR #3104): the row
        stands in landing_refusals, written in its own
        locked transaction — as the lag cure's upsert
        takes the lock for its own transaction alone —
        so the ear's discard of the cycle's composed
        result cannot reach it, and a later failure in
        the cycle cannot take it down. One row per
        standing: a standing refusing again refreshes
        its row's ground and moment where the words
        moved, and writes no second row. Returns the
        ground as it stands composed: where the record
        itself refused, the refusal's words carry that
        failure named, in the wiring cycle's refusal
        form — the composed result is then the only
        record of it, as it is there."""
        try:
            with self._write_lock:
                self._write_db.execute(
                    "INSERT INTO landing_refusals"
                    " (kind, subject, standing, ground)"
                    " VALUES (%s, %s, %s, %s)"
                    " ON CONFLICT (kind, subject, standing)"
                    " DO UPDATE SET ground = EXCLUDED.ground,"
                    " recorded_at = clock_timestamp()"
                    " WHERE landing_refusals.ground"
                    " <> EXCLUDED.ground",
                    (kind, subject, standing, ground))
                self._write_db.commit()
        except Exception as exc:
            try:
                self._write_db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the failure is named below
            return (f"{ground} (the record itself "
                    f"failed: {exc})")
        return ground

    def _assign_repo(self, result, repo, config, *, assign, ground):
        memory = self._landing_memory()
        checkout_root = config["checkout_root"]
        if checkout_root is None:
            if repo not in memory["leg_down"]:
                memory["leg_down"].add(repo)
                result.assignment_refused.append((
                    repo, self._recorded(
                        "assignment", repo, "",
                        "the post-merge leg stands down: no "
                        "checkout root stands in this cycle's "
                        "configuration — the deployment's "
                        "configuration is where the root "
                        "stands")))
            return
        try:
            base_ref, tip = self._leg_ground(repo, ground)
        except Exception as exc:
            result.assignment_refused.append(
                (repo, self._recorded(
                    "assignment", repo, "",
                    f"the leg's ground could not be "
                    f"read: {exc}")))
            return
        if memory["leg_ground"].get(repo) == tip:
            return
        try:
            outcome = self._leg_assign(
                repo, base_ref, tip, config, assign=assign)
        except Exception as exc:
            # One repo's bad tree never dams the cycle
            # behind it: the refusal is recorded
            # unmarked, as a returned refusal is.
            result.assignment_refused.append(
                (repo, self._recorded(
                    "assignment", repo, tip,
                    f"the merge act could not be "
                    f"run: {exc}")))
            return
        form = outcome.get("form", "")
        if form == "refused":
            result.assignment_refused.append(
                (repo, self._recorded(
                    "assignment", repo, tip,
                    str(outcome.get("ground", "")))))
            return
        memory["leg_ground"][repo] = tip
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

    def _leg_ground(self, repo, ground):
        """The leg's ground for one repo: its base
        branch (the repo's default) and that branch's
        standing tip, read through the house's GitHub
        access. A read that refuses raises, and the
        leg names the ground unreadable."""
        if ground is not None:
            return ground(repo)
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

    def _leg_assign(self, repo, base_ref, tip, config, *, assign):
        if assign is not None:
            return assign(repo, base_ref, tip)
        from gameright.core.watchact.landingassign import (
            default_assign,
        )
        credential = None
        if config["app_key"] is not None:
            from gameright.core.watchact.appcredential import (
                AppCredential,
            )
            credential = AppCredential(
                config["app_key"], config["app_id"])
        return default_assign(
            repo, base_ref, tip,
            checkout_root=config["checkout_root"],
            gameright=config["gameright"],
            credential=credential)

    # -- the judging pass and the lag cure --

    def _judge(self, result, row, judged, lagging, *, verdict):
        subject = (f"{row['owner']}/{row['name']}"
                   f"#{int(row['number'])}")
        row_verdict = verdict(
            self._write_db, str(row["owner"]), str(row["name"]),
            int(row["number"]))
        if row_verdict.get("state") != "green":
            # The cheap gate: unsettled, red, or
            # unknown on the layer's own derivation —
            # the act is not summoned, and the row's
            # next movement wakes a fresh read.
            result.not_green += 1
            return
        fingerprint = json.dumps(
            {"head": str(row["head"] or ""),
             "checks": row_verdict.get("checks") or []},
            sort_keys=True, default=str)
        memory = self._landing_memory()
        if memory["cranked"].get(int(row["id"])) == fingerprint:
            result.deduped += 1
            # A deduped row is never re-cranked, but
            # the lag cure still reads it (GR #2926):
            # a landing by another hand leaves the
            # fingerprint unchanged, so without this
            # the row's stale standing could never be
            # cured while this cycle stands.
            from ..domainread import state_stale
            if row_verdict.get("pr_state") == "open" and \
                    state_stale(row_verdict.get("checks") or [],
                                time.time()):
                lagging.append((row, subject, row_verdict))
            return
        judged.append((row, subject, fingerprint, row_verdict))

    def _cure_lag(self, result, row, subject, fingerprint,
                  row_verdict, *, verdict_fn, pull_read,
                  crank=True):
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
        if row_verdict.get("pr_state") != "open":
            return crank, fingerprint
        if not state_stale(row_verdict.get("checks") or [],
                           time.time()):
            return crank, fingerprint
        repo = f"{row['owner']}/{row['name']}"
        number = int(row["number"])
        record = self._pull_read(repo, number, pull_read)
        if record is None:
            return crank, fingerprint
        with self._write_lock:
            from ..domainwrite import DomainWriter
            landed = DomainWriter(self._write_db).land_derived_pull(
                repo, number, record, time.time())
            if not landed:
                return crank, fingerprint
            cured = verdict_fn(
                self._write_db, str(row["owner"]), str(row["name"]),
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

    def _pull_read(self, repo, number, pull_read):
        """One pull request's record, read live through
        the standing live route (the host's GitHub
        access): the record the write side's upsert
        consumes whole. A failed read answers None —
        the cure degrades to the record's own word."""
        if pull_read is not None:
            return pull_read(repo, number)
        from ..github_live import GhCliSource
        return GhCliSource().pull_for(repo, number)

    # -- the crank, in-process --

    def _crank(self, result, row, subject, fingerprint,
               config, *, execute):
        answered, outcome = self._execute_crank(
            f"{row['owner']}/{row['name']}", int(row["number"]),
            config, execute=execute)
        if not answered:
            result.refused.append((
                subject, self._recorded(
                    "crank", subject, fingerprint, outcome)))
            return
        self._landing_memory()["cranked"][int(row["id"])] = fingerprint
        result.cranked.append((subject, outcome))

    def _execute_crank(self, repo, number, config, *, execute):
        if execute is not None:
            return execute(repo, number)
        return _crank_in_process(repo, number, config)

    def start_landing_cycle(self, stop: threading.Event) -> None:
        """The landing cycle's standing ear: the wake
        and domain channels, a stand-up cycle before
        the wait, and a cycle on every notice the
        channels gather (domain_serve_ear's form)."""
        self._landing_thread = start_ear(
            self, stop, name="signal-landing-cycle",
            application_name="serve-landing",
            channels=(domainwake.WAKE_CHANNEL, DOMAIN_CHANNEL),
            cycle=self.derive_landing_cycle)


def _assignment_line(assignment: dict) -> str:
    """The landed line's assignment clause (DD
    #3131): what the merge act did on the merged
    tree, in the act's own answer's terms — the
    watch command's line composition, carried for
    the in-process crank's answer."""
    form = assignment.get("form", "")
    if form == "assigned":
        return ("the merge act assigned "
                + ", ".join(assignment.get("assigned") or [])
                + " on the merged tree, its mechanical "
                "commit pushed as part of the landing")
    if form == "none":
        return ("the merged tree carried no versionless "
                "entry — nothing for the merge act to assign")
    if form == "refused":
        return ("the merge act's assignment refused: "
                + str(assignment.get("ground", ""))
                + " — the refusal stands on the PR's face "
                "and the post-merge leg owns the standing "
                "entries")
    return ("the assignment stands for the landing "
            "cycle's post-merge leg ("
            + str(assignment.get("ground", "")) + ")")


def _crank_in_process(repo, number, config):
    """The standing landing act performed in-process
    (``gameright watch land``'s course, without the
    subprocess): the registration read from the
    estate's watch state — an unregistered PR
    registered in the act under the act's own
    destination, as the command registers it — the
    act run over its board (``landingact.run_land``,
    the estate's checkout root in its configuration),
    the state saved whole, and the act's events
    appended to the estate's sink where one stands.
    The answer is the consumer's crank form — answered
    or not, with the act's own line: the command's
    FAIL grounds (an unreadable board, a refused
    merge, an unreadable state) answer unanswered in
    its refusal words, its PASS grounds answer with
    its line, and an act that raises answers as one
    that could not be run."""
    from gameright.core import watch, watchverdict
    from gameright.core.watchact.landingact import run_land

    state_path = (Path(config["state"]) if config["state"]
                  else watch.default_state_path())
    state, problem = watch.load_state(state_path)
    if problem:
        return False, (f"the act refused: watch land: {problem} "
                       "Nothing was written.")
    entry = watchverdict.find_registration(state, repo, number)
    if entry is None:
        entry = watchverdict.register(state, repo, number, "watch-land")
    try:
        events, outcome = run_land(
            state, entry, checkout_root=config["checkout_root"])
    except Exception as exc:
        return False, f"the act could not be run: {exc}"
    watch.save_state(state_path, state)
    if events and config["sink"]:
        watch.append_events(Path(config["sink"]), events)
    head = f"watch land: {repo} #{number}"
    if outcome.get("acted"):
        mark = outcome.get("mark_card")
        form = (f" for critical-marked GR #{mark}"
                if mark is not None else "")
        line = (f"{head} — landed as a standing act at "
                f"{outcome.get('merge_sha', '')}{form}; the "
                "statement stands on the PR's face; "
                + _assignment_line(outcome.get("assignment") or {}))
        return True, line
    reason = outcome.get("reason", "")
    if reason == "board-unreadable":
        return False, (f"the act refused: {head} — the board "
                       f"could not be read: "
                       f"{outcome.get('error', '')}. Nothing "
                       "was written.")
    if reason == "merge-refused":
        return False, (f"the act refused: {head} — judged "
                       f"settled green, but the merge refused: "
                       f"{outcome.get('error', '')}. The refusal "
                       "stands on the PR's face.")
    return True, (f"{head} — stood down ({reason}); no hand "
                  "was needed and none acted.")
