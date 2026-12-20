"""The scripted movement suite's harness (plan §9, Beat 2).

A ``World`` is one scripted deployment: the fixture sources (a
sandbox board, the queue's dict fixture), a real SQLite journal
in a temp dir, the real router, and the adapters of record driven
at scripted times — ``githubadapter`` over the fixture board,
``queue_adapter`` over its ``DictQueueSource``, and the spine's
runtime/gates/flags adapters. Time is the script's: ``advance``
moves the world clock, ``poll`` runs one adapter cycle at that
time, ``process`` runs the router over whatever the journal
holds, ``tick`` runs the router's timers. Latency is therefore
measured, not waited for: an expected signal's latency is its
``signaled_at − occurred_at`` on the script's clock, against the
plan's budgets (reported ≤10 s; observed ≤60 s at this suite's
30 s poll cadence).

``check_bar`` applies the pass bar to one item's expectations:
every expected signal fires exactly once, 100% of critical
signals fire within budget, ≥98% of all expected signals land
within budget. The bar is asserted per item — stricter than the
plan's suite-global form.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.adapters import FlagsAdapter, GatesAdapter, RuntimeAdapter  # noqa: E402
from gameright.signal.githubadapter import AdapterConfig, GitHubAdapter  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.queue_adapter import (  # noqa: E402
    QueueAdapter, QueueConfig)
from gameright.signal.queue_source import DictQueueSource  # noqa: E402
from gameright.signal.router import ListSink, Router  # noqa: E402
from gameright.signal.sources import (  # noqa: E402
    FixtureFlags,
    FixtureGates,
    FixtureGitHub,
    FixtureRuntime,
    JobRecord,
)

#: 2026-12-17 06:00 CST — the suite's epoch, matching the claim
#: and packet timestamps the scripts write in CST form.
T0 = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc).timestamp()
R = "ViraXVespa/GameRight"
R2 = "ViraXVespa/WhatDwellsBelow"

REPORTED_BUDGET = 10.0
OBSERVED_BUDGET = 60.0


class _SnapshotQueueView:
    """The router's queue read (§3.7's timers) over the queue
    fixture's current snapshot, in sources.py record shape."""

    def __init__(self, source: DictQueueSource):
        self._source = source

    def jobs(self) -> list[JobRecord]:
        snap = self._source.snapshot()
        out: list[JobRecord] = []
        for job_id, job in snap.jobs.items():
            state = ("running" if job_id in snap.running else
                     "finished" if job_id in snap.done else "queued")
            out.append(JobRecord(id=job_id, state=state, kind="",
                                 issue_ref=job.issue or ""))
        return out


class World:
    def __init__(self, tmp_path):
        self.now = T0
        self.gh = FixtureGitHub(now=T0)
        self.runtime = FixtureRuntime()
        self.gates = FixtureGates()
        self.flags = FixtureFlags()
        self.journal = SqliteJournal(tmp_path / "journal.db")
        self.sink = ListSink()
        self.staging: list = []
        self.queue_source = DictQueueSource({}, clock=lambda: self.now)
        self.router = Router(
            self.journal, github=self.gh, queue=_SnapshotQueueView(self.queue_source),
            gates=self.gates, repos=[R], sink=self.sink,
            staging_provider=lambda: list(self.staging),
        )
        self.a_gh = GitHubAdapter(AdapterConfig(repos=(R,), principal_login="ViraXVespa"), sink=lambda event: None, source=self.gh)
        # The suite scripts this house's queue, so its world
        # declares this house's deployment configuration for the
        # queue adapter (host facts are unused over the fixture
        # source; the coordinator map, the staged surface's name,
        # the verification marker, and the staging owner — the
        # desk holding the GPU pool, as the staffing record
        # derives it — are this deployment's).
        self.a_queue = QueueAdapter(
            self.queue_source,
            config=QueueConfig(
                queue_repo="DepthDriver",
                sub_contacts={"DepthDriver": "DepthDriver HQ"},
                staged_surface="feeder",
                verification_markers=(("dd", "smoke"),),
                staging_owner="DepthDriver",
            ))
        self.a_runtime = RuntimeAdapter(self.runtime)
        self.a_gates = GatesAdapter(self.gates)
        self.a_flags = FlagsAdapter(self.flags, principal_persons=("Vira",))

    def advance(self, seconds: float) -> float:
        self.now += seconds
        self.gh.now = self.now
        return self.now

    def set_queue(self, state: dict) -> None:
        """Script the queue's next read (DictQueueSource's shape:
        pending / running / done / staged, in queue record form)."""
        self.queue_source.set_state(state)

    def ingest(self, events) -> None:
        for event in events:
            self.journal.append(event)

    def poll(self, *names: str):
        for name in names or ("gh", "queue", "runtime", "gates", "flags"):
            if name == "gh":
                events = self.a_gh.poll(self.now)
            elif name == "queue":
                events = self.a_queue.poll()
            elif name == "runtime":
                events = self.a_runtime.poll(self.now)
            elif name == "gates":
                events = self.a_gates.poll(self.now)
            else:
                events = self.a_flags.poll(self.now)
            self.ingest(events)
            self.router.note_adapter_poll(name, self.now)
        return self.router.process_available(self.now)

    def baseline(self):
        """The first poll cycle: adapters take their baselines, so
        only movement after this point derives events."""
        return self.poll()

    def process(self):
        return self.router.process_available(self.now)

    def tick(self):
        return self.router.tick(self.now)

    def kinds(self) -> list[str]:
        return [s.kind for s in self.sink.signals]

    def find(self, kind: str) -> list:
        return [s for s in self.sink.signals if s.kind == kind]

    def close(self) -> None:
        self.journal.close()


def check_bar(world: World, expected: list[tuple[str, float, bool]]) -> None:
    """expected: (signal kind, latency budget, critical) per signal
    the item must produce exactly once."""
    within = 0
    for kind, budget, critical in expected:
        matches = world.find(kind)
        assert len(matches) == 1, f"{kind}: expected exactly one signal, got {len(matches)}"
        latency = matches[0].latency
        if latency <= budget:
            within += 1
        else:
            assert not critical, f"{kind}: critical signal late ({latency:.0f}s > {budget:.0f}s)"
    total = len(expected)
    assert total == 0 or within / total >= 0.98, f"only {within}/{total} signals within budget"
