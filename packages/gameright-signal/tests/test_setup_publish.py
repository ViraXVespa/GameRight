"""The shipped setup surface (the Author's addition 1) and the
publish endpoint, exercised the way a fresh operator meets them:
setup from the package's own routes, tokens taken from setup's
own output (shown once), then publish / tail / webhook over HTTP.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.journal import SqliteJournal, open_journal  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
from gameright.signal.publish import make_handler, publish_event  # noqa: E402
from gameright.signal.setup import load_deployment, run_setup  # noqa: E402
import unittest
import tempfile

R = "ViraXVespa/GameRight"

def _token_from_output(lines: list[str], agent: str) -> str:
    for line in lines:
        if line.strip().startswith(f"{agent}:"):
            return line.split(":", 1)[1].strip()
    raise AssertionError(f"no token line for {agent} in setup output")


class SetupPublishTests(unittest.TestCase):
    """The suite in unittest form — CI's suites run unittest
    discovery in a plain interpreter, the house's standing form."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_setup_stands_up_and_refuses_to_restamp(self):
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], ["main"])
        assert found.status == "PASS" and found.fields["ok"]
        for name in ("journal.db", "tokens.json", "deployment.json"):
            assert (root / name).is_file()
        config = load_deployment(str(root))
        assert config["repos"] == [R] and config["webhook_secret"]
        journal = open_journal(config["journal"])
        types = [ev.type for _seq, ev in journal.read().events]
        assert types == ["deployment.started"] and journal.verify().ok
        journal.close()
        # Tokens are stored as hashes only, and they verify.
        store = TokenStore(root / "tokens.json")
        token = _token_from_output(found.lines, "main")
        assert found.fields["agents"] == ["main"]
        assert store.agents() == ["main"]
        assert store.verify(token) == "main"
        raw = (root / "tokens.json").read_text(encoding="utf-8")
        assert token not in raw
        # A second setup over a standing deployment is refused, not layered.
        again = run_setup(str(root), [R], ["main"])
        assert again.status == "FAIL"

    def test_endpoint_publish_tail_and_webhook(self):
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], ["main"])
        config = load_deployment(str(root))
        token = _token_from_output(found.lines, "main")
        journal = SqliteJournal(root / "journal.db")
        tokens = TokenStore(root / "tokens.json")
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(journal, tokens, config["webhook_secret"]))
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{port}"
        try:
            result = publish_event(base, token, {
                "type": "worker.started", "occurred_at": 1000.0, "provenance": "reported",
                "source_key": "runtime:w-1:started", "source_hash": "",
                "repo": R, "refs": {"issue_ref": f"{R}#1"}, "summary": "started",
            })
            assert result["inserted"] is True
            # The same event again: journaled once, reported as duplicate.
            again = publish_event(base, token, {
                "type": "worker.started", "occurred_at": 1000.0, "provenance": "reported",
                "source_key": "runtime:w-1:started", "source_hash": "",
                "repo": R, "refs": {"issue_ref": f"{R}#1"}, "summary": "started",
            })
            assert again["inserted"] is False
            # Tail requires a token and returns the journal.
            request = urllib.request.Request(base + "/tail", headers={"Authorization": f"Bearer {token}"})
            with urllib.request.urlopen(request, timeout=10) as response:
                tail = json.loads(response.read().decode("utf-8"))
            types = [row["event"]["type"] for row in tail["events"]]
            assert types == ["deployment.started", "worker.started"]
            # The live-read contract (the demo surface's fetch): the
            # response names the journal's head so a reader polls
            # incrementally, and the read routes carry CORS for a
            # browser fetch from another origin.
            assert tail["latest"] == 2
            with urllib.request.urlopen(base + "/health", timeout=10) as response:
                assert response.headers.get("Access-Control-Allow-Origin") == "*"
                health = json.loads(response.read().decode("utf-8"))
            # The health form (GR #1346): the count, the chain's
            # standing, and the frontier's position stated in
            # numbers — and the store's own standing beside
            # them (GR #1535): ok here, named so a recovering
            # store's answer differs in kind, not in shape.
            verified_at = health.pop("chain_verified_at")
            # Health names the census. The chain walk is the
            # pump's, so the frontier may still stand at 0.
            assert verified_at >= 0
            through = health.pop("chain_verified_through")
            assert through in (0, 2)
            if through:
                assert verified_at > 0
            assert health == {"events": 2, "chain_ok": True,
                              "chain_first_bad_seq": None,
                              "store": "ok", "store_detail": ""}
            preflight = urllib.request.Request(base + "/tail", method="OPTIONS",
                                               headers={"Origin": "https://example.github.io",
                                                        "Access-Control-Request-Method": "GET"})
            with urllib.request.urlopen(preflight, timeout=10) as response:
                assert response.status == 204
                assert response.headers.get("Access-Control-Allow-Origin") == "*"
            # Webhook: a bad signature is refused, and the
            # refusal itself is journaled (#1173: a refusal is
            # a visible state, not a silence); a good one
            # derives events.
            payload = json.dumps({
                "action": "opened", "repository": {"full_name": R},
                "issue": {"number": 5, "title": "from the webhook", "updated_at": "2026-12-17T12:00:00Z"},
            }).encode("utf-8")
            bad = urllib.request.Request(base + "/webhooks/github", data=payload, method="POST",
                                         headers={"X-GitHub-Event": "issues",
                                                  "X-Hub-Signature-256": "sha256=deadbeef"})
            try:
                urllib.request.urlopen(bad, timeout=10)
                raise AssertionError("a bad signature was accepted")
            except urllib.error.HTTPError as exc:
                assert exc.code == 401
            request = urllib.request.Request(base + "/tail", headers={"Authorization": f"Bearer {token}"})
            with urllib.request.urlopen(request, timeout=10) as response:
                tail = json.loads(response.read().decode("utf-8"))
            receipt = tail["events"][-1]["event"]
            assert receipt["type"] == "trigger.fired"
            assert receipt["refs"]["trigger"] == "webhook"
            assert receipt["refs"]["outcome"] == "refused"
            signature = "sha256=" + hmac.new(
                config["webhook_secret"].encode("utf-8"), payload, hashlib.sha256).hexdigest()
            good = urllib.request.Request(base + "/webhooks/github", data=payload, method="POST",
                                          headers={"X-GitHub-Event": "issues",
                                                   "X-Hub-Signature-256": signature})
            with urllib.request.urlopen(good, timeout=10) as response:
                derived = json.loads(response.read().decode("utf-8"))
            assert derived["appended"] == 1
            assert journal.verify().ok
            # The raw-publisher contract (the setup proof act's find):
            # a minimal body — type + source_key only — lands with the
            # server-side defaults filled and the ingress stamped from
            # the token; a body missing source_key is refused with a
            # 400 that names the field, not a leaked exception.
            minimal = publish_event(base, token, {
                "type": "raw.proof", "source_key": "raw:proof:1", "summary": "minimal body",
            })
            assert minimal["inserted"] is True
            with urllib.request.urlopen(base + "/health", timeout=10) as response:
                # Two reported events, the refusal's receipt,
                # the webhook's derived event, the raw proof.
                assert json.loads(response.read().decode("utf-8"))["events"] == 5
            no_key = urllib.request.Request(
                base + "/events", data=json.dumps({"type": "raw.proof"}).encode("utf-8"),
                method="POST",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
            try:
                urllib.request.urlopen(no_key, timeout=10)
                raise AssertionError("a body without source_key was accepted")
            except urllib.error.HTTPError as exc:
                assert exc.code == 400
                refusal = exc.read().decode("utf-8")
            assert "source_key" in refusal and "TypeError" not in refusal
            assert journal.verify().ok
        finally:
            server.shutdown()
            journal.close()

    def test_setup_writes_the_deployment_declarations(self):
        # The deployment's own declarations (the house-ism sweep's
        # cure, #951): display_tz and flag_receiver stand in
        # deployment.json under role defaults until the deployment
        # declares its own, and the default first agent is the role.
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], [])
        assert found.fields["agents"] == ["orchestrator"]
        config = load_deployment(str(root))
        assert config["display_tz"] == "UTC" and config["flag_receiver"] == "flag-desk"
        root2 = self.tmp_path / "deployment2"
        run_setup(str(root2), [R], ["ops"], display_tz="America/Chicago", flag_receiver="review-desk")
        config2 = load_deployment(str(root2))
        assert config2["display_tz"] == "America/Chicago"
        assert config2["flag_receiver"] == "review-desk"

    def test_flag_receiver_is_the_deployments_declaration(self):
        # F3's cure, witnessed: flag signals route to the receiver the
        # deployment declared, not a shipped seat name.
        from gameright.signal.envelope import make_event
        from gameright.signal.router import Router

        journal = SqliteJournal(self.tmp_path / "journal.db")
        router = Router(journal, flag_receiver="review-desk")
        journal.append(make_event(
            "flag.raised", occurred_at=1000.0, observed_at=1000.0, provenance="observed",
            source_key="flags:f-1:raised", source_record={"flag": "f-1"},
            ingress="flags", refs={"flag": "f-1", "subject": "the build", "principal_flag": True},
            summary="flag raised",
        ))
        signals = router.process_available(1000.0)
        assert [s.receiver for s in signals] == ["review-desk"]
        journal.close()

    def test_display_tz_is_the_deployments_declaration(self):
        # F7's cure, witnessed: rendered times read in the configured
        # zone — UTC undeclared, the deployment's zone once configured.
        from gameright.signal.envelope import configure_display_tz, format_ts

        try:
            configure_display_tz("UTC")
            assert format_ts(0.0).endswith("UTC")
            configure_display_tz("America/Chicago")
            assert format_ts(0.0).endswith("CST")
        finally:
            configure_display_tz("UTC")
