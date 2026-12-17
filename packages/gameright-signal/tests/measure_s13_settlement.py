"""The §13 item 1 settlement measurement (GR #969): journal store,
publish authentication, live reads — the confirming measurement for
the settlement the spine recorded in skeleton form in the build's
first act (GR #952).

Run directly (not a test):

    python tests/measure_s13_settlement.py [scratch-dir]

The denomination this harness executes stands on GR #969's face,
posted before any number was taken. In outline:

- **Shapes are real.** Events are derived by the adapters of record
  (the GitHub webhook deriver over the adapter tests' own fixture
  payloads, the GPU queue differ over scripted queue states, the
  runtime adapter's reported emissions). Volume runs re-key those
  derivations — same shapes, distinct identities — because a year
  of real movement does not exist yet to append.
- **Leg 1** appends to plateaus of 5,000 / 30,000 / 100,000 events
  (300/day denominated) in the settled store, and 5,000 / 30,000 in
  the rejected alternative, measuring append curves, tail, replay,
  verify, and windowed reads at each plateau; then concurrent
  ingress at the store level (two processes; distinct events, then
  the same events from both).
- **Leg 2** serves the committed publish endpoint and runs the
  attack cases denominated on #969, each against its expected
  outcome, with the journal's count as evidence.
- **Leg 3** probes the built endpoint for the demo page's live-read
  contract (#962 -> #952), then measures a prototype serving read
  bound to that contract against the same journal file the endpoint
  writes: publish->visible latency over 50 trials, and feed-build
  cost per denominated window at the plateaus.

Everything lands in a scratch directory; the printed report and
``results.json`` there are the measurement's record.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve()
PKG = HERE.parents[1]
sys.path.insert(0, str(PKG / "src"))
sys.path.insert(0, str(HERE.parent))  # the tests dir, for fixture builders

from gameright.signal import githubadapter as ga  # noqa: E402
from gameright.signal.adapters import RuntimeAdapter  # noqa: E402
from gameright.signal.envelope import Event  # noqa: E402
from gameright.signal.journal import JsonlJournal, SqliteJournal, TokenStore  # noqa: E402
from gameright.signal.queue_adapter import DictQueueSource, QueueAdapter  # noqa: E402
from gameright.signal.sources import WorkerRecord  # noqa: E402

import test_githubadapter as tgh  # noqa: E402
import test_queue_adapter as tqa  # noqa: E402

RATE_S = 288.0  # 300 events/day, denominated on #969
T0 = 1_765_000_000.0
SCRATCH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="s13-"))
SCRATCH.mkdir(parents=True, exist_ok=True)
RESULTS: dict = {"scratch": str(SCRATCH)}


def pct(samples, q):
    ordered = sorted(samples)
    return ordered[min(len(ordered) - 1, int(len(ordered) * q))] * 1000


def block_stats(samples):
    return {"p50_ms": statistics.median(samples) * 1000, "p95_ms": pct(samples, 0.95)}


# ----------------------------------------------------------------
# Phase 0 — real shapes from the adapters of record
# ----------------------------------------------------------------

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
    identities, occurred_at on the denominated 300/day timeline."""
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


# ----------------------------------------------------------------
# Leg 1 — the stores at plateaus
# ----------------------------------------------------------------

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
    window_start = T0 + (count - 300) * RATE_S  # trailing ~24h at the denominated rate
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


# ----------------------------------------------------------------
# Leg 1b — concurrent ingress at the store level
# ----------------------------------------------------------------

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


# ----------------------------------------------------------------
# Leg 2 — the publish endpoint, as built and as attacked
# ----------------------------------------------------------------

WEBHOOK_SECRET = "s13-measure-webhook-secret"
ENDPOINT_DIR = SCRATCH / "leg2-endpoint"


def free_port() -> int:
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def http(method: str, url: str, body: bytes | None = None, headers: dict | None = None):
    req = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, exc.read()


def start_endpoint(journal_path: Path, tokens_path: Path, port: int) -> subprocess.Popen:
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]);"
        "from gameright.signal.publish import serve;"
        "serve(sys.argv[2], sys.argv[3], sys.argv[4], '127.0.0.1', int(sys.argv[5]))"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", code, str(PKG / "src"), str(journal_path),
         str(tokens_path), WEBHOOK_SECRET, str(port)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    base = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            status, _, _ = http("GET", base + "/health")
            if status == 200:
                return proc
        except Exception:
            pass
        time.sleep(0.1)
    raise RuntimeError(f"endpoint did not come up: {proc.stdout.read() if proc.stdout else ''}")


def health_count(base: str) -> int:
    status, _, body = http("GET", base + "/health")
    assert status == 200
    return json.loads(body)["events"]


def leg2(pool: list[Event]):
    ENDPOINT_DIR.mkdir(parents=True, exist_ok=True)
    journal_path = ENDPOINT_DIR / "journal.db"
    tokens_path = ENDPOINT_DIR / "tokens.json"
    store = TokenStore(tokens_path)
    token_a = store.issue("agent-a")
    token_b = store.issue("agent-b")
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    proc = start_endpoint(journal_path, tokens_path, port)
    cases: dict[str, dict] = {}

    def record(name, expected, actual_status, extra=None):
        cases[name] = {"expected": expected, "status": actual_status,
                       "ok": actual_status == expected, **(extra or {})}

    auth_a = {"Authorization": f"Bearer {token_a}", "Content-Type": "application/json"}
    sample = list(volume_stream(pool, 40))

    def event_body(ev: Event, **overrides) -> bytes:
        data = ev.to_dict()
        data.update(overrides)
        return json.dumps(data).encode("utf-8")

    n0 = health_count(base)
    status, _, _ = http("POST", base + "/events", event_body(sample[0]))
    record("1_no_token", 401, status, {"count_delta": health_count(base) - n0})

    n0 = health_count(base)
    status, _, _ = http("POST", base + "/events", event_body(sample[1]),
                        {"Authorization": "Bearer never-issued", "Content-Type": "application/json"})
    record("2_wrong_token", 401, status, {"count_delta": health_count(base) - n0})

    status, _, body = http("POST", base + "/events", event_body(sample[2], ingress="agent-b"), auth_a)
    tail_status, _, tail_body = http("GET", base + "/tail?from=1", headers=auth_a)
    stored = [e["event"] for e in json.loads(tail_body)["events"]
              if e["event"]["event_id"] == sample[2].event_id]
    record("3_valid_token_ingress_spoof", 202, status,
           {"stored_ingress": stored[0]["ingress"] if stored else None,
            "ok": status == 202 and bool(stored) and stored[0]["ingress"] == "agent-a"})

    n0 = health_count(base)
    bad = sample[3].to_dict()
    bad["provenance"] = "forged"
    status, _, _ = http("POST", base + "/events", json.dumps(bad).encode("utf-8"), auth_a)
    record("4_malformed_event", 400, status, {"count_delta": health_count(base) - n0})

    n0 = health_count(base)
    s1, _, b1 = http("POST", base + "/events", event_body(sample[4]), auth_a)
    s2, _, b2 = http("POST", base + "/events", event_body(sample[4]), auth_a)
    record("5_duplicate_publish", 202, s2,
           {"first_status": s1, "second_inserted": json.loads(b2).get("inserted"),
            "count_delta": health_count(base) - n0,
            "ok": s1 == 202 and s2 == 202 and json.loads(b2).get("inserted") is False
                  and health_count(base) - n0 == 1})

    payload = tgh.comment_payload(comment_id=777_001, body="webhook specimen")
    raw = json.dumps(payload).encode("utf-8")
    wh = {"Content-Type": "application/json", "X-GitHub-Event": "issue_comment"}
    n0 = health_count(base)
    status, _, _ = http("POST", base + "/webhooks/github", raw, wh)
    record("7_webhook_no_signature", 401, status, {"count_delta": health_count(base) - n0})

    wrong_sig = "sha256=" + hmac.new(WEBHOOK_SECRET.encode(), b"other body", hashlib.sha256).hexdigest()
    n0 = health_count(base)
    status, _, _ = http("POST", base + "/webhooks/github", raw,
                        {**wh, "X-Hub-Signature-256": wrong_sig})
    record("8_webhook_wrong_signature", 401, status, {"count_delta": health_count(base) - n0})

    good_sig = "sha256=" + hmac.new(WEBHOOK_SECRET.encode(), raw, hashlib.sha256).hexdigest()
    n0 = health_count(base)
    status, _, body = http("POST", base + "/webhooks/github", raw,
                           {**wh, "X-Hub-Signature-256": good_sig})
    record("9_webhook_correct_signature", 200, status,
           {"count_delta": health_count(base) - n0, "response": json.loads(body)})

    status, _, _ = http("GET", base + "/tail?from=1")
    record("10_tail_no_token", 401, status)
    status, _, _ = http("GET", base + "/tail?from=1", headers=auth_a)
    record("11_tail_with_token", 200, status)
    status, _, body = http("GET", base + "/health")
    record("12_health_public", 200, status, {"response": json.loads(body)})

    # Case 6 — revocation. The committed serve() loads its TokenStore
    # once at startup, so revocation is exercised the way a deployment
    # performs it: revoke in the store file, restart the endpoint,
    # then publish. The reload requirement is part of the record.
    store2 = TokenStore(tokens_path)
    assert store2.revoke("agent-b")
    proc.terminate()
    proc.wait(timeout=30)
    proc = start_endpoint(journal_path, tokens_path, port)
    n0 = health_count(base)
    status, _, _ = http("POST", base + "/events", event_body(sample[5]),
                        {"Authorization": f"Bearer {token_b}", "Content-Type": "application/json"})
    record("6_revoked_token_after_reload", 401, status, {"count_delta": health_count(base) - n0})
    status, _, _ = http("POST", base + "/events", event_body(sample[6]), auth_a)
    cases["6b_agent_a_survives_restart"] = {"expected": 202, "status": status, "ok": status == 202}

    # Case 13 — the token store at rest.
    text = tokens_path.read_text(encoding="utf-8")
    mode = oct(tokens_path.stat().st_mode & 0o777)
    cases["13_token_store_at_rest"] = {
        "expected": "hashes only, mode 0600",
        "mode": mode,
        "raw_token_present": token_a in text or token_b in text,
        "hash_present": TokenStore._hash(token_a) in text,
        "ok": mode == "0o600" and token_a not in text and TokenStore._hash(token_a) in text,
    }
    return {"cases": cases, "base": base, "proc": proc, "port": port,
            "journal_path": journal_path, "tokens_path": tokens_path, "token_a": token_a}


# ----------------------------------------------------------------
# Leg 3 — the live-read path
# ----------------------------------------------------------------

FEED_ORIGIN = "https://viraxvespa.github.io"


def build_feed(journal, window_s: float, anchor: float, method: str):
    """The prototype serving read, bound to the #962 contract's shape.
    Returns (payload_bytes, build_ms, events_in_window)."""
    start = time.perf_counter()
    if method == "full":
        rows = journal.read().events
    else:  # tail: widen until the window's start is reached
        n = 4096
        rows = journal.tail(n).events
        while rows and rows[0][1].occurred_at > anchor - window_s and n < journal.count():
            n *= 4
            rows = journal.tail(n).events
    events = [ev for _, ev in rows if anchor - window_s <= ev.occurred_at <= anchor + 60]
    events.sort(key=lambda ev: ev.occurred_at)
    payload = {"envelope": "signaling-journal/1", "served_at": time.time(),
               "events": [ev.to_dict() for ev in events]}
    body = json.dumps(payload).encode("utf-8")
    return body, (time.perf_counter() - start) * 1000, len(events)


def leg3_asbuilt(base: str) -> dict:
    probes = {}
    for route in ("/feed", "/journal", "/events"):
        status, headers, _ = http("GET", base + route)
        probes[route] = {"status": status,
                         "cors": headers.get("Access-Control-Allow-Origin")}
    status, headers, body = http("GET", base + "/tail?from=1")
    probes["/tail_unauthenticated"] = {"status": status,
                                       "cors": headers.get("Access-Control-Allow-Origin")}
    return probes


def leg3(pool: list[Event], journal_path: Path) -> dict:
    journal = SqliteJournal(journal_path)
    count = journal.count()
    anchor = max(ev.occurred_at for _, ev in journal.tail(1).events)
    windows = {}
    for name, window_s in (("1h", 3600), ("24h", 86_400), ("7d", 604_800)):
        entry = {}
        for method in ("full", "tail"):
            body, ms, n = build_feed(journal, window_s, anchor, method)
            entry[method] = {"bytes": len(body), "build_ms": ms, "events": n}
        windows[name] = entry
    journal.close()

    # Live trials: the real endpoint writes the same journal file;
    # the prototype feed reads it at view time.
    tokens_path = SCRATCH / "leg3-tokens.json"
    store = TokenStore(tokens_path)
    token = store.issue("agent-live")
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    proc = start_endpoint(journal_path, tokens_path, port)

    feed_journal = SqliteJournal(journal_path)
    feed_port = free_port()
    feed_anchor = {"now": time.time()}

    class FeedHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def do_GET(self):  # noqa: N802
            if not self.path.startswith("/feed"):
                self.send_response(404)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            body, _, _ = build_feed(feed_journal, 86_400, time.time(), "tail")
            payload = json.loads(body)
            payload["served_at"] = time.time()
            body = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", FEED_ORIGIN)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    feed_server = ThreadingHTTPServer(("127.0.0.1", feed_port), FeedHandler)
    threading.Thread(target=feed_server.serve_forever, daemon=True).start()
    feed_base = f"http://127.0.0.1:{feed_port}"

    latencies, ages = [], []
    cors_seen = None
    trials = list(volume_stream(pool, 50))
    for ev in trials:
        now = time.time()
        live = replace(ev, occurred_at=now, observed_at=now,
                       source_key=f"{ev.source_key}#live", event_id="")
        status, _, _ = http("POST", base + "/events",
                            json.dumps(live.to_dict()).encode("utf-8"),
                            {"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        assert status == 202, status
        t_post = time.time()
        found = None
        while time.time() - t_post < 15:
            fstatus, fheaders, fbody = http("GET", feed_base + "/feed",
                                            headers={"Origin": FEED_ORIGIN})
            t_fetch = time.time()
            if cors_seen is None:
                cors_seen = fheaders.get("Access-Control-Allow-Origin")
            feed = json.loads(fbody)
            if any(e["event_id"] == live.event_id for e in feed["events"]):
                found = t_fetch - t_post
                ages.append(t_fetch - feed["served_at"])
                break
            time.sleep(0.025)
        assert found is not None, "published event never became visible"
        latencies.append(found)
    feed_server.shutdown()
    feed_journal.close()
    proc.terminate()
    proc.wait(timeout=30)
    return {"journal_events": count, "windows": windows,
            "publish_visible_s": {"p50": statistics.median(latencies),
                                  "p95": pct(latencies, 0.95), "max": max(latencies)},
            "served_at_age_s": {"p50": statistics.median(ages), "max": max(ages)},
            "cors_header": cors_seen, "trials": len(latencies)}


# ----------------------------------------------------------------
# Main
# ----------------------------------------------------------------

def save_results() -> None:
    out = SCRATCH / "results.json"
    prior = {}
    if out.is_file():
        prior = json.loads(out.read_text(encoding="utf-8"))
    prior.update(RESULTS)
    out.write_text(json.dumps(prior, indent=2, default=str), encoding="utf-8")
    print(f"results written: {out}", flush=True)


def main() -> None:
    phases = (sys.argv[2] if len(sys.argv) > 2 else "1,1b,2").split(",")
    print(f"scratch: {SCRATCH} phases: {phases}", flush=True)
    gh = github_pool(30)
    qu = queue_pool(30)
    rt = runtime_pool(30)
    RESULTS["shapes"] = {"github": shape_report(gh), "queue": shape_report(qu),
                         "runtime": shape_report(rt)}
    print(f"shapes: {RESULTS['shapes']}", flush=True)
    pool = gh + qu + rt
    save_results()

    if "1" in phases:
        print("leg 1: stores at plateaus...", flush=True)
        RESULTS["leg1"] = leg1(pool)
        save_results()
    if "1b" in phases:
        print("leg 1b: concurrent ingress...", flush=True)
        RESULTS["leg1b"] = leg1b(pool)
        save_results()
    if "2" in phases:
        print("leg 2: endpoint attacks...", flush=True)
        leg2_out = leg2(pool)
        RESULTS["leg2"] = {"cases": leg2_out["cases"]}
        print("leg 3: as-built probes...", flush=True)
        RESULTS["leg3_asbuilt"] = leg3_asbuilt(leg2_out["base"])
        leg2_out["proc"].terminate()
        leg2_out["proc"].wait(timeout=30)
        save_results()
        print("leg 3: live-read measurement...", flush=True)
        RESULTS["leg3"] = leg3(pool, SCRATCH / "leg1-sqlite" / "journal.db")
        save_results()
    print(json.dumps(RESULTS, indent=2, default=str), flush=True)


if __name__ == "__main__":
    main()
