from __future__ import annotations
import statistics
import sys
from pathlib import Path
HERE = Path(__file__).resolve()
PKG = HERE.parents[1]
sys.path.insert(0, str(PKG / "src"))
sys.path.insert(0, str(HERE.parent))  # the tests dir, for fixture builders

import tempfile
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from gameright.signal import githubadapter as ga  # noqa: E402
from gameright.signal.adapters import RuntimeAdapter  # noqa: E402
from gameright.signal.envelope import Event  # noqa: E402
from gameright.signal.queue_adapter import DictQueueSource, QueueAdapter  # noqa: E402
from gameright.signal.sources import WorkerRecord  # noqa: E402
import test_githubadapter as tgh  # noqa: E402
import test_queue_adapter as tqa  # noqa: E402







RATE_S = 288.0  # 300 events/day, stated on #969


T0 = 1_765_000_000.0


SCRATCH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="s13-"))


SCRATCH.mkdir(parents=True, exist_ok=True)


RESULTS: dict = {"scratch": str(SCRATCH)}


def pct(samples, q):
    ordered = sorted(samples)
    return ordered[min(len(ordered) - 1, int(len(ordered) * q))] * 1000


def block_stats(samples):
    return {"p50_ms": statistics.median(samples) * 1000, "p95_ms": pct(samples, 0.95)}


def iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def github_pool(cycles: int) -> list[Event]:
    out: list[Event] = []
    for j in range(cycles):
        base = T0 + j * 3600
        n = 1000 + j
        out += ga.events_from_webhook(tgh.CONFIG, "issues", tgh.issue_payload(
            "opened", number=n, created=iso(base), updated=iso(base)), observed_at=base + 5)
        out += ga.events_from_webhook(tgh.CONFIG, "issues", tgh.issue_payload(
            "closed", number=n, state="closed", created=iso(base), updated=iso(base + 600),
            closed_at=iso(base + 600)), observed_at=base + 605)
        out += ga.events_from_webhook(tgh.CONFIG, "issue_comment", tgh.comment_payload(
            comment_id=9000 + j, body="/claim\nAgent: fixture\nRow: signaling"), observed_at=base + 700)
        out += ga.events_from_webhook(tgh.CONFIG, "issue_comment", tgh.comment_payload(
            author="ViraXVespa", comment_id=9500 + j, body="Ruled: proceed."), observed_at=base + 800)
        out += ga.events_from_webhook(tgh.CONFIG, "pull_request", tgh.pr_payload(
            "opened", number=2000 + j), observed_at=base + 900)
        out += ga.events_from_webhook(tgh.CONFIG, "pull_request", tgh.pr_payload(
            "closed", number=2000 + j, merged=True, merged_at=iso(base + 1200)), observed_at=base + 1205)
        out += ga.events_from_webhook(tgh.CONFIG, "issues", tgh.issue_payload(
            "labeled", number=n, label="claimed", updated=iso(base + 300)), observed_at=base + 305)
    return out


def queue_pool(jobs: int) -> list[Event]:
    clock = tqa.Clock()
    source = DictQueueSource({}, clock=clock)
    adapter = QueueAdapter(source)
    adapter.poll()
    out: list[Event] = []
    for j in range(jobs):
        jid = f"job-{j}"
        states = [
            {"staged": [tqa.entry(f"entry-{j}")]},
            {"pending": [tqa.job(jid)], "staged": []},
            {"running": [tqa.job(jid)]},
            {"done": [{"job": tqa.job(jid), "result": tqa.result(jid)}]},
            {},
        ]
        for state in states:
            clock.step()
            source.set_state(state)
            out += adapter.poll()
    return out


def runtime_pool(workers: int) -> list[Event]:
    adapter = RuntimeAdapter()
    out: list[Event] = []
    for j in range(workers):
        started = T0 + j * 3600
        rec = WorkerRecord(worker_id=f"w-{j}", sub_contact="hq", issue_ref="GameRight#969",
                           state="running", started_at=started, last_heartbeat=started)
        out.append(adapter.report_started(rec, now=started + 1))
        done = WorkerRecord(worker_id=f"w-{j}", sub_contact="hq", issue_ref="GameRight#969",
                            state="finished", started_at=started, last_heartbeat=started + 900,
                            finished_at=started + 1800)
        out.append(adapter.report_finished(done, now=started + 1801,
                                           proof_ref="https://github.com/ViraXVespa/GameRight/pull/1"))
    return out


def shape_report(pool: list[Event]) -> dict:
    sizes = [len(ev.canonical().encode("utf-8")) for ev in pool]
    return {"events": len(pool), "bytes_min": min(sizes),
            "bytes_p50": int(statistics.median(sizes)), "bytes_p95": int(pct([s / 1000 for s in sizes], 0.95)),
            "bytes_max": max(sizes)}


def volume_stream(pool: list[Event], total: int):
    """Re-keyed derivations of the pool: same shapes, distinct
    identities, occurred_at on the stated 300/day timeline."""
    i = 0
    cycle = 0
    while i < total:
        for ev in pool:
            if i >= total:
                return
            occurred = T0 + i * RATE_S
            yield replace(ev, occurred_at=occurred, observed_at=occurred + 0.25,
                          source_key=f"{ev.source_key}#v{cycle}", event_id="")
            i += 1
        cycle += 1
