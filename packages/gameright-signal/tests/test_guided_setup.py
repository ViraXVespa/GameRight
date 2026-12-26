"""The guided setup form (GR #1556): the defaults the guide
states, made by the act — the local surface enrolled when no
agents are named, the one publish token placed beside the
deployment for its readers, and the walk's next steps printed
in order. (The walk's last verification — the deployment's own
page, served by the endpoint itself — stood in the journal
serve's form until GR #2024 retired that serve; the domain
serve's page is the domainserve suite's ground.)
"""

from __future__ import annotations

import stat
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import commands  # noqa: E402
from gameright.signal.setup import guided_root, load_deployment, run_setup  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402

import tempfile

R = "ViraXVespa/GameRight"


def _token_from_output(lines: list[str], agent: str) -> str:
    for line in lines:
        if line.strip().startswith(f"{agent}:"):
            return line.split(":", 1)[1].strip()
    raise AssertionError(f"no token line for {agent} in setup output")


class GuidedSetupTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_guided_enrolls_the_local_surface_and_places_its_token(self):
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], [], guided=True)
        assert found.status == "PASS" and found.fields["ok"]
        assert found.fields["agents"] == ["muse"] and found.fields["guided"]
        token = _token_from_output(found.lines, "muse")
        placed = root / "muse.token"
        assert placed.is_file()
        assert placed.read_text(encoding="utf-8").strip() == token
        assert stat.S_IMODE(placed.stat().st_mode) == 0o600
        # The hash store stays the verification record.
        assert TokenStore(root / "tokens.json").verify(token) == "muse"
        # The walk's next steps print in order, naming the
        # deployment they were laid down for.
        text = "\n".join(found.lines)
        serve_at = text.index("gameright signal serve")
        enroll_at = text.index("gameright signal publish worker.started")
        tail_at = text.index("gameright signal tail")
        page_at = text.index("See the chain on its page")
        assert serve_at < enroll_at < tail_at < page_at
        assert "http://127.0.0.1:8790/" in text[page_at:]

    def test_guided_honours_one_named_bearer(self):
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], ["ada"], guided=True)
        assert found.status == "PASS"
        assert found.fields["agents"] == ["ada"]
        placed = root / "ada.token"
        assert placed.is_file()
        assert placed.read_text(encoding="utf-8").strip() == \
            _token_from_output(found.lines, "ada")
        assert not (root / "muse.token").exists()

    def test_setup_refuses_a_token_per_surface(self):
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], ["ada", "grace"], guided=True)
        assert found.status == "FAIL"
        assert found.fields["reason"] == "one publish token per deployment"
        text = "\n".join(found.lines)
        assert "one publish token per deployment" in text
        assert "--desk" in text and "--worker" in text
        assert "does not mint a token per surface" in text
        assert not root.exists()

    def test_standing_form_is_unchanged(self):
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], [])
        assert found.status == "PASS"
        assert found.fields["agents"] == ["orchestrator"]
        assert not (root / "orchestrator.token").exists()
        assert not any("Guided stand-up" in line for line in found.lines)

    def test_guided_root_is_the_stated_default(self):
        assert guided_root() == Path.home() / "signal-deployment"

    def test_setup_cmd_guided_without_root_uses_the_default(self):
        default = self.tmp_path / "signal-deployment"
        ctx = SimpleNamespace(
            args=SimpleNamespace(
                root=None, guided=True, repos=R, agents="",
                port=8790, host=None, tz=None, flag_receiver=None,
                journal_backend=None, journal_dsn=None),
            out=[])
        with mock.patch.object(commands.setup, "guided_root", return_value=default):
            status, fields = commands.setup_cmd(ctx)
        assert status == "PASS" and fields["ok"]
        assert (default / "deployment.json").is_file()
        assert (default / "muse.token").is_file()

if __name__ == "__main__":
    unittest.main()
