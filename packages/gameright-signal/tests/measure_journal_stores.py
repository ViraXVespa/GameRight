"""The §13 item 1 measurement harness: journal store + publish auth.

Run directly (not a test):

    python tests/measure_journal_stores.py [events]

It builds both candidate journal stores in a scratch directory,
appends the same synthetic movement (house-scale envelopes), and
measures the operations the settlement turns on: append latency,
tail read, full replay, chain verification, on-disk size, and the
publish-token verification cost. The printed table is the evidence
the settlement in this package's README records.
"""

from __future__ import annotations

import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.journal_jsonl import JsonlJournal  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402


def synthetic_events(n: int) -> list:
    base = 1_765_000_000.0
    events = []
    for i in range(n):
        events.append(
            make_event(
                "pr.merged" if i % 7 == 0 else "issue.updated",
                occurred_at=base + i,
                observed_at=base + i + 0.25,
                provenance="observed",
                source_key=f"github:ViraXVespa/GameRight:pr:{1000 + i}:merged",
                source_record={"number": 1000 + i, "merged_at": base + i},
                ingress="github-webhook",
                repo="ViraXVespa/GameRight",
                refs={"pr": 1000 + i, "url": f"https://example.invalid/pr/{1000 + i}"},
                summary=f"PR #{1000 + i} merged",
            )
        )
    return events


def measure_store(name: str, journal, events: list, path: Path) -> dict:
    appends = []
    for event in events:
        start = time.perf_counter()
        journal.append(event)
        appends.append(time.perf_counter() - start)
    start = time.perf_counter()
    tail = journal.tail(100)
    tail_s = time.perf_counter() - start
    start = time.perf_counter()
    full = journal.read()
    replay_s = time.perf_counter() - start
    start = time.perf_counter()
    verdict = journal.verify()
    verify_s = time.perf_counter() - start
    journal.close()
    size = sum(p.stat().st_size for p in path.parent.glob(path.name + "*") if p.is_file())
    assert len(tail.events) == 100 and len(full.events) == len(events) and verdict.ok
    return {
        "store": name,
        "append_ms_p50": statistics.median(appends) * 1000,
        "append_ms_p95": sorted(appends)[int(len(appends) * 0.95)] * 1000,
        "tail100_ms": tail_s * 1000,
        "replay_ms": replay_s * 1000,
        "verify_ms": verify_s * 1000,
        "bytes_per_event": size / len(events),
    }


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    events = synthetic_events(n)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        rows.append(measure_store("sqlite", SqliteJournal(base / "journal.db"), events, base / "journal.db"))
        rows.append(measure_store("jsonl", JsonlJournal(base / "journal.jsonl"), events, base / "journal.jsonl"))
        tokens = TokenStore(base / "tokens.json")
        token = tokens.issue("measure-agent")
        start = time.perf_counter()
        for _ in range(1000):
            assert tokens.verify(token) == "measure-agent"
        auth_us = (time.perf_counter() - start) / 1000 * 1_000_000
    print(f"journal store measurement — {n} events, this machine, {time.strftime('%Y-%m-%d %H:%M %Z')}")
    print("| store | append p50 (ms) | append p95 (ms) | tail-100 (ms) | replay (ms) | verify (ms) | bytes/event |")
    print("|---|---|---|---|---|---|---|")
    for row in rows:
        print(
            f"| {row['store']} | {row['append_ms_p50']:.3f} | {row['append_ms_p95']:.3f} "
            f"| {row['tail100_ms']:.1f} | {row['replay_ms']:.1f} | {row['verify_ms']:.1f} "
            f"| {row['bytes_per_event']:.0f} |"
        )
    print(f"publish-token verify: {auth_us:.1f} µs per call (1000 calls, one agent on file)")


if __name__ == "__main__":
    main()
