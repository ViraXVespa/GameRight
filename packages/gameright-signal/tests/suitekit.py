"""The scripted movement suite's harness (plan §9, Beat 2).

A ``World`` is one scripted deployment: the fixture sources (a
sandbox board, a fixture queue, a fixture runtime), a real SQLite
journal in a temp dir, the real router, and the adapters driven at
scripted times. Time is the script's: ``advance`` moves the world
clock, ``poll`` runs one adapter cycle at that time, ``process``
runs the router over whatever the journal holds, ``tick`` runs the
router's timers. Latency is therefore measured, not waited for:
an expected signal's latency is its ``signaled_at − occurred_at``
on the script's clock, against the plan's budgets (reported ≤10 s;
observed ≤60 s at this suite's 30 s poll cadence).

``check_bar`` applies the pass bar to one item's expectations:
every expected signal fires exactly once, 100% of critical signals
fire within budget, ≥98% of all expected signals land within
budget. The bar is asserted per item — stricter than the plan's
suite-global form.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.adapters import (  # noqa: E402
    FlagsAdapter,
    GatesAdapter,
    GitHubPollAdapter,
    QueueAdapter,
    RuntimeAdapter,
)
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.router import ListSink, Router  # noqa: E402
from gameright.signal.sources import (  # noqa: E402
    FixtureFlags,
    FixtureGates,
    FixtureGitHub,
    FixtureQueue,
    FixtureRuntime,
)

#: 2026-12-17 06:00 CST — the suite's epoch, matching the claim and
#: packet timestamps the scripts write in CST form.
T0 = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc).timestamp()
R = "ViraXVespa/GameRight"
R2 = "ViraXVespa/WhatDwellsBelow"

REPORTED_BUDGET = 10.0
OBSERVED_BUDGET = 60.0


class World:
    def __init__(self, tmp_path):
        self.now = T0
        self.gh = FixtureGitHub(now=T0)
        self.queue = FixtureQueue()
        self.runtime = FixtureRuntime()
        self.gates = FixtureGates()
        self.flags = FixtureFlags()
        self.journal = SqliteJournal(tmp_path / "journal.db")
        self.sink = ListSink()
        self.staging: list = []
        self.router = Router(
            self.journal, github=self.gh, queue=self.queue, gates=self.gates,
            repos=[R], sink=self.sink, staging_provider=lambda: list(self.staging),
        )
        self.a_gh = GitHubPollAdapter(self.gh, [R])
        self.a_queue = QueueAdapter(self.queue)
        self.a_runtime = RuntimeAdapter(self.runtime)
        self.a_gates = GatesAdapter(self.gates)
        self.a_flags = FlagsAdapter(self.flags)
        self._adapters = {
            "gh": self.a_gh, "queue": self.a_queue, "runtime": self.a_runtime,
            "gates": self.a_gates, "flags": self.a_flags,
        }

    def advance(self, seconds: float) -> float:
        self.now += seconds
        self.gh.now = self.now
        return self.now

    def ingest(self, events) -> None:
        for event in events:
            self.journal.append(event)

    def poll(self, *names: str):
        for name in names or ("gh", "queue", "runtime", "gates", "flags"):
            adapter = self._adapters[name]
            self.ingest(adapter.poll(self.now))
            self.router.note_adapter_poll(adapter.name, self.now)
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
