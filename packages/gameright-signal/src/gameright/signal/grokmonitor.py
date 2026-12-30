"""The Grok Monitor's runner form (GR #2327): the
standing process that stands ``build_grok_monitor``
over a Grok session store in a deployment — the form
the Muse feed's runner (``agentfeed``'s
``FeedMonitorRunner``) carries for its store, over
this Monitor's whole-store read.

The wake is GR #1723's settled form: the watchdog
package's filesystem events over the store as the
accelerator (any write fires a settled cycle — the
driver's read is incremental by its own cursor, so a
cycle is whole-store by construction), the kept
cursor as the truth the events advance, and a slow
backstop cycle behind both. The first cycle is the
silent baseline, as every adapter's is. The frontier
— the driver cursor and the derivation's scaffolding
beside it — persists after every cycle that moves it,
to the standing place the deployment names, and a
restart hands it back whole: a finish that lands
after a restart still derives for a worker spawned
before it.

The deployment's own act stands this runner under
its supervisor beside the surface's other processes,
pointed at the surface's session store and the
domain connection its deployment carries; this
module is the form that act stands, in the package,
so the act is a configuration and not a composition.

The cycle carries the enrolment pass as well
(GR #2883): the registry baseline and the standing
stores' moments (``domainenrolment``), run through
the monitor's sink at each cycle's close, in the
feed runner's form.

Where the deployment names its emissions file, the
runner carries the runtime intake over it as well
(GR #2340): the reported movements — a wrapper's
started and finished emissions — land on the domain
through the same cycle that derives the store's, so
one standing process lands both feeds.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

# The accelerator's engine and its standing statement,
# shared by import from the feed runner's module, as
# the Monitor shares the session source's stated forms.
from .agentfeed import _load_watchdog, accelerator_standing
from .domainmonitor import build_grok_monitor
from .domainruntime import DomainRuntimeIntake
from .runtimeadapter import RuntimeAdapter

__all__ = ["GrokMonitorRunner", "build_grok_runner"]


class GrokMonitorRunner:
    """The Monitor's standing process over one Grok
    session store: event-fired cycles on the
    accelerator, backstop cycles on the interval, the
    frontier persisted after every cycle. A cycle that
    fails is logged and the loop stands — the next wake
    or backstop retries it; ``on_cycle_error`` is the
    deployment's recovery for a failed cycle (a dropped
    database connection, re-made), called with the
    failure and itself guarded."""

    def __init__(self, monitor, *, cursor_path=None,
                 backstop_seconds=120.0, settle_seconds=1.0,
                 max_wait_seconds=5.0, log=print,
                 on_cycle_error=None, intake=None):
        self.monitor = monitor
        self.intake = intake
        self.cursor_path = Path(cursor_path) if cursor_path else None
        self.backstop_seconds = float(backstop_seconds)
        self.settle_seconds = float(settle_seconds)
        self.max_wait_seconds = float(max_wait_seconds)
        self.log = log
        self.on_cycle_error = on_cycle_error
        self._wake = None  # a threading.Event, while serving
        self.cycles = 0

    # -- one cycle --

    def cycle(self) -> int:
        """One derivation cycle over the whole store:
        the movements land through the monitor's sink,
        and the frontier persists. Where an emissions
        intake stands (GR #2340), its poll runs beside
        the monitor's: the runtime's reported movements
        land through the domain writer in the same
        cycle. The cycle's enrolment pass (GR #2883)
        closes it, through the monitor's sink. Returns
        the movements derived."""
        now = time.time()
        events = self.monitor.poll(now)
        if self.intake is not None:
            self.intake.poll(now)
        self._enrolment_pass(now)
        self.cycles += 1
        self._persist()
        return len(events)

    def _enrolment_pass(self, now: float) -> None:
        """The cycle's enrolment leg (GR #2883): the
        enrolment derivation run through the monitor's
        sink, in the cycle's own act — the registry
        baseline and the standing stores' moments
        landing beside the movements, in the feed
        runner's form. A sink that carries no pass (a
        monitor standing sinkless, a unit double) skips
        it whole. The pass's failure states itself in
        the runner's log and the cycle stands: the
        movements the cycle derived are landed already,
        and the next cycle retries the pass."""
        sink = getattr(self.monitor, "sink", None)
        derive = getattr(sink, "derive_enrolments", None)
        if derive is None:
            return
        try:
            writes = derive(
                datetime.fromtimestamp(now, timezone.utc))
        except Exception as exc:
            self.log(f"grok-monitor-runner: the enrolment "
                     f"pass failed ({exc}) — the cycle's "
                     f"movements stand, and the next cycle "
                     f"retries the pass")
            return
        if writes:
            self.log(f"grok-monitor-runner: the enrolment "
                     f"pass landed {len(writes)} row(s): "
                     f"{', '.join(writes)}")

    def _guarded_cycle(self) -> None:
        try:
            self.cycle()
        except Exception as exc:
            self.log(f"grok-monitor-runner: a cycle failed "
                     f"({exc}) — the loop stands, and the "
                     f"next wake or backstop retries it")
            if self.on_cycle_error is not None:
                try:
                    self.on_cycle_error(exc)
                except Exception:
                    pass  # a failed recovery is the next
                    # cycle's to retry

    def _persist(self):
        if self.cursor_path is None:
            return
        try:
            tmp = self.cursor_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.monitor.frontier()))
            tmp.replace(self.cursor_path)
        except OSError as exc:
            self.log(f"grok-monitor-runner: the frontier's "
                     f"standing place refused its write "
                     f"({exc}) — the in-process frontier "
                     f"stands, and the next cycle retries "
                     f"the persist")

    # -- the wake --

    def _handler_class(self, base):
        runner = self

        class _Wake(base):
            def on_any_event(self, event):
                if runner._wake is not None:
                    runner._wake.set()

        return _Wake

    def serve(self, *, stop_after_cycles=None):
        """Stand the loop: the baseline cycle, then
        event-fired cycles on the accelerator and
        backstop cycles on the interval, until stopped
        from outside (the deployment supervisor owns
        the process) or ``stop_after_cycles`` cycles
        have run (a test's bound)."""
        import threading

        self._wake = threading.Event()
        self.log(f"grok-monitor-runner: {accelerator_standing()}")
        observer = None
        loaded = _load_watchdog()
        if loaded is not None:
            Observer, base = loaded
            observer = Observer()
            observer.schedule(
                self._handler_class(base)(),
                str(self.monitor.driver.root), recursive=True)
            observer.start()
        try:
            self.cycle()  # the baseline: silent, whole-store
            while stop_after_cycles is None \
                    or self.cycles < stop_after_cycles:
                fired = self._wake.wait(self.backstop_seconds)
                if fired:
                    # a burst settles before its cycle:
                    # writes landing inside the settle join
                    # the same cycle, up to the wait's bound
                    deadline = time.time() + self.max_wait_seconds
                    while time.time() < deadline:
                        self._wake.clear()
                        if not self._wake.wait(self.settle_seconds):
                            break
                    self._wake.clear()
                self._guarded_cycle()
        finally:
            if observer is not None:
                observer.stop()
                observer.join()


def build_grok_runner(db, root, *, cursor_path=None,
                      sub_contacts=None, emissions_path=None,
                      **runner_form):
    """The runner standing over the Grok session store
    at ``root``, its movements landing through the
    domain sink on ``db``: ``build_grok_monitor`` under
    the runner form, with the frontier the deployment's
    standing place already carries handed back where
    one stands — the whole of what a deployment's act
    composes. Where ``emissions_path`` names the
    deployment's emissions file (GR #2340), the runner
    also carries the runtime intake over that file:
    each cycle polls it beside the store, and the
    reported movements land on the domain in the same
    act. The intake's first poll is its baseline, as
    every adapter's is — the file's standing history is
    not re-reported; the movements that land are the
    ones emitted after the runner first stands."""
    cursor = None
    if cursor_path and Path(cursor_path).is_file():
        try:
            cursor = json.loads(
                Path(cursor_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cursor = None  # an unreadable frontier states
            # nothing; the baseline re-read is the form
    monitor = build_grok_monitor(
        db, root, sub_contacts=sub_contacts, cursor=cursor)
    intake = None
    if emissions_path:
        intake = DomainRuntimeIntake(
            db, RuntimeAdapter(emissions_path=str(emissions_path)))
    return GrokMonitorRunner(
        monitor, cursor_path=cursor_path, intake=intake,
        **runner_form)
