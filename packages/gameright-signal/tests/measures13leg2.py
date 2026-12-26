from __future__ import annotations
import hashlib
import hmac
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from gameright.signal.envelope import Event  # noqa: E402
from gameright.signal.journal import JsonlJournal, SqliteJournal, TokenStore  # noqa: E402
import test_githubadapter as tgh  # noqa: E402
from measures13kit import PKG, SCRATCH, volume_stream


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
