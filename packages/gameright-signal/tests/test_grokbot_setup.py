"""Unit tests for grok-bot-setup and observe CLI commands."""
from __future__ import annotations

import json
import os
import stat
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from gameright.signal.commands.grokbot import grok_bot_setup_cmd, observe_cmd
from gameright.signal.grokbotdriver import (
    BUNDLE_FILENAME,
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


# Command coverage names these catalog ids: "signal grok-bot-setup", "signal observe".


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
                    token_env="GAMERIGHT_PUBLISH_TOKEN",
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
            token="tok-123",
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
                token_env="GAMERIGHT_MISSING_TEST_TOKEN",
                json=False,
            )
        )
        os.environ.pop("GAMERIGHT_MISSING_TEST_TOKEN", None)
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
            os.environ["GAMERIGHT_TEST_OBSERVE_TOKEN"] = "tok-123"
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
                    token_env="GAMERIGHT_TEST_OBSERVE_TOKEN",
                    json=False,
                )
            )
            _text, fields = observe_cmd(ctx)
        finally:
            grokbot_cmds.push_observation = original
            os.environ.pop("GAMERIGHT_TEST_OBSERVE_TOKEN", None)
        self.assertTrue(fields["ok"])
        self.assertEqual(fields["http_status"], 202)
        self.assertEqual(fields["accepted"], 1)
        self.assertNotIn("status", fields)


if __name__ == "__main__":
    unittest.main()
