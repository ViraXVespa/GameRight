"""The generic wake hook (GR #1565): one script per desk,
generated from the desk's registry entry — the form the
wake-proof specimen proved on the issue's face.

The specimens: the generated script asks the serve for the
desk's undelivered delivery rows and acknowledges them
through the ack route; it carries no cursor file and reads
no event stream (the two hand-rolled parts of the standing
hooks, absent by construction); the command refuses a desk
the registry does not address, and generates for one it
does.
"""

from __future__ import annotations

import sys
import tempfile
import types
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.commands import wake_script_cmd  # noqa: E402
from gameright.signal.deliveries import wake_prompt, wake_script  # noqa: E402
from gameright.signal import typedstore as typedstore_mod  # noqa: E402
from faketypedstorekit import FakeTypedStore  # noqa: E402


class WakeScriptFormTests(unittest.TestCase):
    def test_the_script_asks_the_store_one_question(self):
        script = wake_script("GameRight", "http://127.0.0.1:18790",
                             "/deploy/orchestrator.token")
        self.assertIn("/deliveries?desk=GameRight", script)
        self.assertIn("/deliveries/ack", script)
        self.assertIn('source "$HATCH_HOOK_RUNTIME"', script)
        # The hand-rolled parts, absent: no tail of the event
        # stream, no cursor state file under the hooks state
        # directory. (The header comment names the absence in
        # words; the mechanism itself never appears.)
        self.assertNotIn("/tail", script)
        self.assertNotIn("hooks/state", script)
        self.assertNotIn("last_seq", script)

    def test_the_prompt_names_the_desk_and_the_rows(self):
        prompt = wake_prompt("DepthDriver")
        self.assertIn("DepthDriver", prompt)
        self.assertIn("delivery row", prompt)


class WakeScriptCommandTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        # The deployment form (GR #2212): a deployment whose
        # record declares the domain layer's reference; the
        # command's store open is patched to the fixture
        # store below, so the reference is never dialed.
        self.deployment = Path(self._tmpdir.name) / "deployment"
        self.deployment.mkdir()
        (self.deployment / "deployment.json").write_text(
            '{"domain": "postgres://fixture.invalid/db"}',
            encoding="utf-8")

    def tearDown(self):
        self._tmpdir.cleanup()

    def _ctx(self, desk: str):
        args = types.SimpleNamespace(
            deployment=str(self.deployment), desk=desk,
            endpoint=None, token_file="/deploy/orchestrator.token")
        return types.SimpleNamespace(args=args, out=[])

    def test_an_unregistered_desk_is_refused(self):
        ctx = self._ctx("GameRight")
        with mock.patch.object(
                typedstore_mod, "open_typed_store",
                lambda ref: FakeTypedStore()):
            status, fields = wake_script_cmd(ctx)
        self.assertEqual(status, "FAIL")
        self.assertTrue(any("names no chat" in line for line in ctx.out))

    def test_a_registered_desk_generates(self):
        # The command's store open is patched to the
        # fixture store (GR #2037): the specimens judge the
        # generation and the registry refusal, and the
        # store's own open is the gated suites' ground.
        store = FakeTypedStore()
        store.register_desk("GameRight", "chat-42")
        ctx = self._ctx("GameRight")
        with mock.patch.object(
                typedstore_mod, "open_typed_store",
                lambda ref: store):
            status, fields = wake_script_cmd(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["chat_id"], "chat-42")
        text = "\n".join(ctx.out)
        self.assertIn("/deliveries?desk=GameRight", text)
        self.assertIn("chat  chat-42".replace("  ", " "), text.replace("  ", " "))


if __name__ == "__main__":
    unittest.main()
