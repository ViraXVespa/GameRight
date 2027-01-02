"""The live suite's runner: one continuous scenario,
its legs paced at a watchable rate, its account printed
as it goes. On a leg's failure the run files its own
repro — a mechanically written issue carrying the
required command line — and enrolls in its own notify
for that issue's closure through the wiring form; the
`wait` act stands on the delivery.

The run's own enrollment is its worker record: the run
emits its started at its open and its finished at its
close for the worker it is named with, so a run that
stops without finishing stands as a silent worker the
detection reads — the suite is never an instance of the
hole it exists to catch (GR #3031's class).
"""
from __future__ import annotations

import subprocess
import tempfile
import time

from gameright.core.found import issuefields

from . import legs as legmod
from . import reads

REPO = "ViraXVespa/GameRight"

#: The legs in the scenario's order. The specimen issue
#: opens as scenario setup between domain and claims;
#: the legs are the scoping unit on a failure, not the
#: run's shape.
LEG_ORDER = (
    "surface", "domain", "claims", "wake", "relay",
    "presentation", "design", "protocol", "wiring",
    "queue", "cleanup",
)

_LEGS = {
    "surface": legmod.leg_surface,
    "domain": legmod.leg_domain,
    "claims": legmod.leg_claims,
    "wake": legmod.leg_wake,
    "relay": legmod.leg_relay,
    "presentation": legmod.leg_presentation,
    "design": legmod.leg_design,
    "protocol": legmod.leg_protocol,
    "wiring": legmod.leg_wiring,
    "queue": legmod.leg_queue,
    "cleanup": legmod.leg_cleanup,
}


class Run:
    """The run's shared state: its connections (a read
    connection for assertions, a write connection the
    relay's writer stands on — the suite writes only
    through senders, and the relay command's own writer
    is one), its heads in the notices record, and the
    specimens it has stood."""

    def __init__(self, db, write_db, connect, *, deployment: str,
                 serve_url: str, root: str, repo: str = REPO,
                 worker: str = "", pace: float = 3.0,
                 bound: float = 300.0, fold_bound: float = 240.0,
                 wiring_bound: float = 420.0):
        self.db = db
        self.write_db = write_db
        self._connect = connect
        self.deployment = deployment
        self.serve_url = serve_url
        self.root = root
        self.repo = repo
        self.worker = worker or f"suite-run-{int(time.time())}"
        self.pace = pace
        self.bound = bound
        self.fold_bound = fold_bound
        self.wiring_bound = wiring_bound
        self.run_id = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
        self.heads = {
            "public": reads.notice_head(db, "public"),
            "design": reads.notice_head(db, "design"),
        }
        self.conditions_before = reads.conditions_digest(db)
        self.issue_number: int | None = None
        self.domain_worker = ""
        self.claim_holder = ""
        self.specimens: list[str] = []
        self.queue_tree = ""
        self.wiring_worktree = ""
        self.wiring_pr: int | None = None
        self.scratch = tempfile.mkdtemp(prefix="suite3028-")
        self.results: list[legmod.Leg] = []

    def fresh_connection(self):
        return self._connect()


def repro_body(run: Run, leg: legmod.Leg) -> str:
    """The mechanically written repro: the leg, its
    evidence, and the suite's required command line for
    reproduction — the same text every run files for the
    same failure."""
    command = (f"gameright signal suite run --legs {leg.name}"
               f" --deployment {run.deployment}")
    evidence = "\n".join(f"- {line}" for line in leg.lines)
    return (
        f"Filed mechanically by the live NOTIFY suite (GR #3028),"
        f" run {run.run_id}: the {leg.name} leg"
        f" ({leg.channel or 'the closing account'}) failed against"
        " the live layer.\n\n"
        f"Reproduce with:\n\n```\n{command}\n```\n\n"
        f"The leg's evidence, as read at the failure:\n\n{evidence}\n\n"
        "The suite stands enrolled in its own notify for this"
        " issue's closure (the wiring registration named in the"
        " run's account); on closure it re-runs scoped, then"
        " whole. A full clean run is the suite's done"
        " condition."
    )


def file_repro(run: Run, leg: legmod.Leg) -> tuple[int, str]:
    """File one leg's repro and arm the suite's own
    notify on its closure. Returns (issue number,
    trigger name). The filing carries its Priority
    field beside its label (GR #3188): set in the
    filing act, after the enrollment stands — the
    suite's recovery is never the field's hostage —
    and a refused set is named on the card's own face,
    its field standing empty, never dressed as set."""
    title = (f"Live suite hole: the {leg.name} leg's message drops"
             f" (run {run.run_id})")
    done = subprocess.run(
        ["gh", "issue", "create", "--repo", run.repo,
         "--title", title, "--body", repro_body(run, leg),
         "--label", "priority:high", "--label", "task:signal"],
        capture_output=True, text=True, cwd=run.root or None,
        timeout=120,
    )
    if done.returncode != 0:
        raise RuntimeError(f"the repro filing refused:"
                           f" {done.stderr.strip()[:300]}")
    number = int(done.stdout.strip().rstrip("/").rsplit("/", 1)[-1])
    trigger = f"suite-repro-{number}-closed"
    legmod._cli(
        run, "signal", "trigger-arm", "--name", trigger,
        "--panel", "issues", "--repo", run.repo,
        "--number", str(number), "--field", "state",
        "--equals", "closed", "--desk", "GameRight",
        "--kind", "wiring.fired",
        "--summary",
        f"suite3028 repro #{number} (the {leg.name} leg) stands"
        " closed — re-run scoped, then whole.",
        "--deployment", run.deployment)
    try:
        issuefields.set_field(run.repo, number, "Priority", "high")
    except issuefields.FieldError as exc:
        subprocess.run(
            ["gh", "issue", "comment", str(number),
             "--repo", run.repo, "--body",
             "Filed mechanically by the live suite: its "
             "Priority field could not be set in the filing "
             f"act ({exc}) — the field stands empty on this "
             "card, named here rather than dressed as filed "
             "(GR #3188's form)."],
            capture_output=True, text=True, cwd=run.root or None,
            timeout=120)
    return number, trigger


def run_suite(db, write_db, connect, *, deployment: str,
              serve_url: str, root: str, repo: str = REPO,
              worker: str = "", only: tuple[str, ...] = (),
              pace: float = 3.0, bound: float = 300.0,
              fold_bound: float = 240.0, wiring_bound: float = 420.0,
              file_repros: bool = True, emit_self: bool = True,
              out=print) -> tuple[bool, list[str]]:
    """Run the scenario (or the named legs alone, the
    scoped form). Returns (clean, account lines)."""
    run = Run(db, write_db, connect, deployment=deployment,
              serve_url=serve_url, root=root, repo=repo,
              worker=worker, pace=pace, bound=bound,
              fold_bound=fold_bound, wiring_bound=wiring_bound)
    account: list[str] = []

    def say(line: str) -> None:
        account.append(line)
        out(line)

    census = reads.channel_census(db)
    say(f"live suite run {run.run_id} — one continuous scenario"
        f" from the muse surface")
    say("channel census at the run's open: " + ", ".join(
        f"{name} {count}" for name, count in sorted(census.items())))
    if emit_self:
        # The run's own record stands readonly: a worker
        # id in the seat form derives the seat's course and
        # its started emission takes the course's tree —
        # the run is watched work, not a dispatch, and its
        # record must stand independent of any seat's
        # occupation of the tree it runs from.
        found = legmod._emit(
            run, "started", run.worker,
            "Live suite: one continuous run over every channel",
            assignment="CPR", readonly=True)
        if found.status != "PASS":
            say(f"the run's own started emission refused:"
                f" {found.lines}")
            return False, account
    names = [n for n in LEG_ORDER if not only or n in only]
    if only:
        # A scoped run still opens its specimen issue where
        # a named leg needs it, and always closes with the
        # cleanup leg.
        if "cleanup" not in names:
            names.append("cleanup")
    failed: list[legmod.Leg] = []
    for name in names:
        if name in ("claims", "wake") and not run.issue_number:
            number = legmod.open_specimen_issue(run)
            say(f"scenario setup: specimen issue #{number} opened")
        try:
            leg = _LEGS[name](run)
        except Exception as exc:  # a leg that throws is a
            # failed leg on its evidence — never a dead run:
            # the account continues to cleanup and the repro
            # filing, and the run's own finished emission
            # still fires (GR #3031's class).
            leg = legmod.Leg(name, None)
            leg.say(f"the leg raised: {type(exc).__name__}:"
                    f" {exc}")
        run.results.append(leg)
        mark = "PASS" if leg.ok else "FAIL"
        say(f"[{mark}] leg {leg.name} ({leg.channel or 'closing'})")
        for line in leg.lines:
            say(f"    {line}")
        if not leg.ok:
            failed.append(leg)
        if pace:
            time.sleep(pace)
    for leg in failed:
        if not file_repros:
            say(f"hole (unfiled, --no-file-repros): the {leg.name}"
                " leg — its repro stands in this account alone")
            continue
        try:
            number, trigger = file_repro(run, leg)
            say(f"hole filed: GameRight#{number} (the {leg.name}"
                f" leg); the suite stands enrolled on its closure"
                f" ({trigger})")
        except RuntimeError as exc:
            say(f"the {leg.name} leg's repro could not be filed:"
                f" {exc}")
    clean = not failed
    if emit_self:
        legmod._emit(
            run, "finished", run.worker,
            "Live suite run closed: "
            + ("every leg verified" if clean else
               "holes filed, named in the account"),
            proof="GameRight#3028", readonly=True)
    say("RESULT " + ("PASS" if clean else "FAIL")
        + f" run={run.run_id} legs={len(run.results)}"
        + f" failed={len(failed)}")
    return clean, account


def wait_for_issue(db, *, repo: str = REPO, number: int,
                   bound: float | None = None,
                   pace: float = 5.0) -> tuple[bool, list[str]]:
    """The wait act: stand on the suite's own notify for
    a repro issue's closure — the delivery the wiring
    enrollment writes — until it stands or the bound
    passes. No timed poll stands in the layer's chain;
    this is a run's wait for its own enrollment, read
    back from the outbox."""
    lines: list[str] = []
    trigger = f"suite-repro-{number}-closed"
    row = reads.trigger_row(db, trigger)
    if row is None:
        return False, [f"no enrollment trigger stands for"
                       f" GameRight#{number} ({trigger})"]
    lines.append(f"enrollment {trigger} stands; waiting on its"
                 " delivery")
    deadline = None if bound is None else time.monotonic() + bound
    while True:
        rows = reads.deliveries_for(db, "wiring.fired",
                                    f"repro #{number}", 0)
        if rows:
            lines.append(f"delivery {rows[0][0]}: {rows[0][3]}")
            return True, lines
        if deadline is not None and time.monotonic() >= deadline:
            lines.append("the bound passed with no delivery — the"
                         " issue stands unclosed, or the firing"
                         " did not land; the delivery's absence is"
                         " the read")
            return False, lines
        time.sleep(pace)
