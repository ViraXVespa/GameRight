from __future__ import annotations
import json
import statistics
import threading
import time
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from gameright.signal.envelope import Event  # noqa: E402
from gameright.signal.journal import JsonlJournal, SqliteJournal, TokenStore  # noqa: E402
from measures13kit import RESULTS, SCRATCH, pct, volume_stream
from measures13leg2 import free_port, http, start_endpoint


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


def save_results() -> None:
    out = SCRATCH / "results.json"
    prior = {}
    if out.is_file():
        prior = json.loads(out.read_text(encoding="utf-8"))
    prior.update(RESULTS)
    out.write_text(json.dumps(prior, indent=2, default=str), encoding="utf-8")
    print(f"results written: {out}", flush=True)
