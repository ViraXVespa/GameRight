"""Unit tests for grok-bot-setup and observe CLI commands."""
from __future__ import annotations

import json
import stat
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from surfaceauthkit import signed_in
from gameright.signal.commands.grokbot import grok_bot_setup_cmd, observe_cmd
from gameright.signal.grokbotdriver.setup import actuator_prompt
from gameright.signal.grokbotdriver import (
    BUNDLE_FILENAME,
    build_setup_bundle,
    build_observation_payload,
    push_observation,
    run_grok_bot_setup,
)


class _FakeResp:
    def __init__(self, status: int, body: dict):
        self.status = status
        self._body = json.dumps(body).encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False




class TestGrokBotSetupAndObserveCli(unittest.TestCase):
    def test_setup_creates_0600_secret_and_never_prints_it(self):
        with TemporaryDirectory() as tmp:
            ctx = SimpleNamespace(
                out=[],
                args=SimpleNamespace(
                    desk="signal-grok",
                    serve_url="http://100.64.0.1:8790",
                    webhook_url="https://bot.example/hook/1",
                    out_dir=tmp,
                    secret_file=None,
                    json=False,
                ),
            )
            status_str, fields = grok_bot_setup_cmd(ctx)
            text = "\n".join(ctx.out)
            self.assertEqual(status_str, "PASS")
            self.assertTrue(fields["ok"])
            self.assertTrue(fields["secret_created"])

            sec_path = Path(fields["secret_file"])
            mode = stat.S_IMODE(sec_path.stat().st_mode)
            self.assertEqual(mode, 0o600)
            secret_val = sec_path.read_text(encoding="utf-8").strip()
            self.assertGreaterEqual(len(secret_val), 32)
            self.assertNotIn(secret_val, text)
            self.assertNotIn(secret_val, json.dumps(fields))

            bundle = json.loads((Path(tmp) / BUNDLE_FILENAME).read_text(encoding="utf-8"))
            self.assertNotIn(secret_val, json.dumps(bundle))
            self.assertEqual(bundle["desk"], "signal-grok")
            self.assertEqual(bundle["serve"]["observations_url"], "http://100.64.0.1:8790/observations")
            self.assertEqual(bundle["grok_bot_routine"]["trigger"], {"type": "webhook"})
            self.assertEqual(bundle["house_relay_target"]["webhook_url"], "https://bot.example/hook/1")

            # Re-run preserves existing secret
            res2 = run_grok_bot_setup(
                desk="signal-grok", serve_url="http://100.64.0.1:8790", out_dir=tmp
            )
            self.assertFalse(res2["secret_created"])
            self.assertEqual(sec_path.read_text(encoding="utf-8").strip(), secret_val)

    def test_observe_payload_push_and_missing_token_guard(self):
        payload = build_observation_payload(
            desk="signal", worker="gb-1", kind="activity", summary="testing", occurred_at=55.0
        )
        self.assertEqual(payload["kind"], "activity")
        self.assertEqual(payload["worker"], "gb-1")
        self.assertEqual(payload["desk"], "signal")
        self.assertTrue(payload["source_key"].startswith("grok-bot:signal:gb-1:activity:"))

        captured = {}

        def fake_opener(req, timeout=10.0):
            captured["url"] = req.full_url
            captured["auth"] = req.get_header("Authorization")
            captured["body"] = json.loads(req.data.decode("utf-8"))
            return _FakeResp(202, {"accepted": 1, "duplicates": 0, "total": 1})

        status, data = push_observation(
            serve_url="http://100.64.0.1:8790",
            signed={"Authorization": "Bearer tok-123", "X-GameRight-Surface": "grok-bot"},
            desk="signal",
            worker="gb-1",
            kind="started",
            summary="hi",
            opener=fake_opener,
        )
        self.assertEqual(status, 202)
        self.assertEqual(data["accepted"], 1)
        self.assertEqual(captured["url"], "http://100.64.0.1:8790/observations")
        self.assertEqual(captured["auth"], "Bearer tok-123")
        self.assertEqual(captured["body"]["kind"], "started")

        ctx = SimpleNamespace(
            out=[],
            args=SimpleNamespace(
                serve_url="http://127.0.0.1:8790",
                desk="signal",
                worker="gb-1",
                kind="started",
                summary="",
                label="",
                source_key="",
                issue_ref="",
                surface="/nonexistent/missing.json",
                json=False,
            )
        )
        _text, fields = observe_cmd(ctx)
        self.assertFalse(fields["ok"])

    def test_observe_serve_payload_status_key_does_not_collide(self):
        # No field may be named "status" — the reporter's finish takes
        # status positionally — and the real serve's payload carries
        # its own "status" key; the command crashed after every
        # successful push (GR #2287).
        import gameright.signal.commands.grokbot as grokbot_cmds

        original = grokbot_cmds.push_observation
        grokbot_cmds.push_observation = lambda **kw: (
            202, {"accepted": 1, "duplicates": 0, "status": "standing"})
        try:
            tmp = TemporaryDirectory()
            config = signed_in(tmp.name, "grok-bot")
            ctx = SimpleNamespace(
                out=[],
                args=SimpleNamespace(
                    serve_url="http://127.0.0.1:8790",
                    desk="signal",
                    worker="gb-1",
                    kind="started",
                    summary="",
                    label="",
                    source_key="",
                    issue_ref="",
                    surface=config,
                    json=False,
                )
            )
            _text, fields = observe_cmd(ctx)
        finally:
            grokbot_cmds.push_observation = original
            tmp.cleanup()
        self.assertTrue(fields["ok"])
        self.assertEqual(fields["http_status"], 202)
        self.assertEqual(fields["accepted"], 1)
        self.assertNotIn("status", fields)


class TestActuatorPrompt(unittest.TestCase):
    """GR #2448, leg 4: the routine contract actuates.
    The bundle's routine spec carries the actuation
    instruction in the routine's own form — distinct
    from the desk wake prompt, whose posture (a
    notification, not a dispatch) is the desk form
    and stands untouched for the desk wake hooks."""

    def test_the_bundle_carries_the_actuator_form(self):
        with TemporaryDirectory() as tmp:
            bundle = build_setup_bundle(
                desk="Refactorer",
                serve_url="http://100.64.0.1:8790",
                secret_file=str(Path(tmp) / "s.secret"))
            intent = bundle["grok_bot_routine"]["prompt_intent"]
            self.assertEqual(intent, actuator_prompt("Refactorer"))
            self.assertNotIn("notification, not a dispatch", intent)

    def test_the_actuation_instruction_names_its_terms(self):
        prompt = actuator_prompt("Refactorer")
        self.assertIn("Refactorer", prompt)
        # An ask is taken up in the firing itself.
        self.assertIn("carrying an ask is yours to act on", prompt)
        self.assertIn("begin the work it asks for", prompt)
        # The started observation names the delivery in
        # the standing source-key form.
        self.assertIn("started observation naming the delivery",
                      prompt)
        self.assertIn(":delivery:", prompt)
        self.assertIn(":started", prompt)
        # The answer stands as the return on the record
        # the delivery names.
        self.assertIn("your return on the record the delivery"
                      " names", prompt)
        # No ask: the notice form, filed quietly.
        self.assertIn("carrying no ask is a notice", prompt)
        self.assertIn("file it quietly", prompt)

    def test_the_reply_term_stands_distinct(self):
        """GR #2759, item 1: beside the return on the
        record, the prompt names the reply — a delivery
        of the routine's own, written to the delivery's
        sender through the reply form, its address
        derived by the write."""
        prompt = actuator_prompt("Refactorer")
        self.assertIn("An answer back to the surface that "
                      "sent the delivery is a different act",
                      prompt)
        self.assertIn("gameright signal deliver "
                      "--reply-to <the delivery's id>", prompt)
        self.assertIn("under your own surface configuration",
                      prompt)
        self.assertIn("signed route on the serve's face",
                      prompt)
        self.assertIn("derives the reply's address from "
                      "the delivery's sender", prompt)
        self.assertIn("the original's id stands in the "
                      "reply's refs", prompt)

    def test_the_bundle_names_the_delivery_write_route(self):
        """GR #2759, item 2: the bundle's serve member
        names the write route beside its read and ack
        URLs, in the same form."""
        with TemporaryDirectory() as tmp:
            bundle = build_setup_bundle(
                desk="Refactorer",
                serve_url="http://100.64.0.1:8790",
                secret_file=str(Path(tmp) / "s.secret"))
            self.assertEqual(
                bundle["serve"]["deliveries_write_url"],
                "http://100.64.0.1:8790/deliveries")


if __name__ == "__main__":
    unittest.main()
