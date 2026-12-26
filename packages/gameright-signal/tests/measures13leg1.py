from __future__ import annotations
import json
import subprocess
import sys
import time
from pathlib import Path
from gameright.signal.envelope import Event  # noqa: E402
from gameright.signal.journal import JsonlJournal, SqliteJournal, TokenStore  # noqa: E402
from measures13kit import PKG, RATE_S, SCRATCH, T0, block_stats, volume_stream


def plateau_ops(journal, count: int) -> dict:
    start = time.perf_counter()
    tail = journal.tail(100)
    tail_ms = (time.perf_counter() - start) * 1000
    start = time.perf_counter()
    full = journal.read()
    replay_ms = (time.perf_counter() - start) * 1000
    start = time.perf_counter()
    verdict = journal.verify()
    verify_ms = (time.perf_counter() - start) * 1000
    window_start = T0 + (count - 300) * RATE_S  # trailing ~24h at the stated rate
    start = time.perf_counter()
    windowed = [ev for _, ev in full.events if ev.occurred_at >= window_start]
    window_filter_ms = (time.perf_counter() - start) * 1000
    start = time.perf_counter()
    tailwin = [ev for _, ev in journal.tail(4096).events if ev.occurred_at >= window_start]
    tailwin_ms = (time.perf_counter() - start) * 1000
    return {"count": count, "tail100_ms": tail_ms, "replay_ms": replay_ms,
            "verify_ms": verify_ms, "verify_ok": verdict.ok,
            "window_events": len(windowed), "window_filter_ms": window_filter_ms,
            "tail_window_events": len(tailwin), "tail_window_ms": tailwin_ms,
            "dead_letters": len(full.dead_letters)}


def run_store(kind: str, stream: list[Event], plateaus: list[int], wall_cap_s: float) -> dict:
    path = SCRATCH / f"leg1-{kind}" / ("journal.db" if kind == "sqlite" else "journal.jsonl")
    journal = SqliteJournal(path) if kind == "sqlite" else JsonlJournal(path)
    samples: list[float] = []
    blocks: dict[str, dict] = {}
    ops: dict[str, dict] = {}
    started = time.perf_counter()
    capped = False
    for idx, ev in enumerate(stream, start=1):
        t = time.perf_counter()
        journal.append(ev)
        samples.append(time.perf_counter() - t)
        if idx in plateaus:
            ops[str(idx)] = plateau_ops(journal, idx)
        if idx % 5000 == 0:
            blocks[str(idx)] = block_stats(samples[-5000:])
        if idx % 250 == 0 and time.perf_counter() - started > wall_cap_s and idx < len(stream):
            blocks[f"partial-{idx}"] = block_stats(samples[-(idx % 5000 or 5000):])
            capped = True
            break
    journal.close()
    size = sum(p.stat().st_size for p in path.parent.glob(path.name + "*") if p.is_file())
    return {"appended": len(samples), "capped": capped, "blocks": blocks, "plateaus": ops,
            "bytes_per_event": size / max(1, len(samples))}


def leg1(pool: list[Event]) -> dict:
    total_sqlite = list(volume_stream(pool, 100_000))
    sqlite = run_store("sqlite", total_sqlite, [5_000, 30_000, 100_000], wall_cap_s=3600)
    jsonl = run_store("jsonl", total_sqlite[:30_000], [5_000, 30_000], wall_cap_s=900)
    return {"sqlite": sqlite, "jsonl": jsonl}


APPEND_WORKER = '''
import json, sys
sys.path.insert(0, sys.argv[1])
from gameright.signal.envelope import Event
from gameright.signal.journal import open_journal
path, events_file, out_file = sys.argv[2], sys.argv[3], sys.argv[4]
events = [Event.from_dict(d) for d in json.loads(open(events_file).read())]
journal = open_journal(path)
inserted, duplicates, errors = 0, 0, []
for ev in events:
    try:
        r = journal.append(ev)
        if r.inserted:
            inserted += 1
        else:
            duplicates += 1
    except Exception as exc:
        errors.append(f"{type(exc).__name__}: {exc}")
json.dump({"inserted": inserted, "duplicates": duplicates, "errors": errors},
          open(out_file, "w"))
'''


def run_children(journal_path: Path, event_sets: list[list[Event]], tag: str) -> list[dict]:
    worker = SCRATCH / "append_worker.py"
    worker.write_text(APPEND_WORKER, encoding="utf-8")
    procs, outs = [], []
    for k, events in enumerate(event_sets):
        ef = SCRATCH / f"{tag}-events-{k}.json"
        ef.write_text(json.dumps([ev.to_dict() for ev in events]), encoding="utf-8")
        of = SCRATCH / f"{tag}-out-{k}.json"
        outs.append(of)
        procs.append(subprocess.Popen(
            [sys.executable, str(worker), str(PKG / "src"), str(journal_path), str(ef), str(of)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))
    results = []
    for proc, of in zip(procs, outs):
        proc.wait(timeout=600)
        results.append(json.loads(of.read_text(encoding="utf-8")))
    return results


def leg1b(pool: list[Event]) -> dict:
    distinct = list(volume_stream(pool, 1000))
    race = list(volume_stream(pool, 100))
    p1 = SCRATCH / "leg1b-distinct" / "journal.db"
    r1 = run_children(p1, [distinct[:500], distinct[500:]], "distinct")
    j1 = SqliteJournal(p1)
    v1 = j1.verify()
    c1 = j1.count()
    j1.close()
    p2 = SCRATCH / "leg1b-race" / "journal.db"
    r2 = run_children(p2, [race, race], "race")
    j2 = SqliteJournal(p2)
    v2 = j2.verify()
    c2 = j2.count()
    j2.close()
    return {"distinct": {"children": r1, "rows": c1, "verify_ok": v1.ok},
            "race": {"children": r2, "rows": c2, "verify_ok": v2.ok}}
