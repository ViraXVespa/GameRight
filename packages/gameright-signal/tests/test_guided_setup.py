"""The guided setup form (GR #1556): the defaults the guide
states, made by the act — the local surface enrolled when no
agents are named, the one publish token placed beside the
deployment for its readers, and the walk's next steps printed
in order. The guided form declares the domain layer itself
(GR #2037 — the one deployment form that stands); the
database probe is stubbed here, the specimens' subject being
the guided form's own acts, and the walk's last verification
— the deployment's own page, served by the endpoint itself —
is the domainserve suite's ground.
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
from gameright.signal.setup import standup as standup_mod  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402

import tempfile

R = "ViraXVespa/GameRight"
DSN = "postgres://specimen@127.0.0.1/specimen"


def _token_from_output(lines: list[str], agent: str) -> str:
    for line in lines:
        if line.strip().startswith(f"{agent}:"):
            return line.split(":", 1)[1].strip()
    raise AssertionError(f"no token line for {agent} in setup output")


class GuidedSetupTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        # The probe is the stand-up's database act; the
        # guided specimens judge the form's own acts, so
        # the probe stands stubbed (the gated suites prove
        # it against a real server).
        self._probe = mock.patch.object(
            standup_mod, "_probe_domain_database", lambda dsn: None)
        self._probe.start()

    def tearDown(self):
        self._probe.stop()
        self._tmpdir.cleanup()

    def test_guided_enrolls_the_local_surface_and_places_its_token(self):
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], [], guided=True, journal_dsn=DSN)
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
        populate_at = text.index("gameright signal populate")
        serve_at = text.index("gameright signal serve")
        enroll_at = text.index("gameright signal publish worker.started")
        page_at = text.index("See the chain on its page")
        assert populate_at < serve_at < enroll_at < page_at
        assert "http://127.0.0.1:8790/" in text[page_at:]

    def test_guided_honours_one_named_bearer(self):
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], ["ada"], guided=True, journal_dsn=DSN)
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

    def test_the_journal_form_is_refused(self):
        # The standing form's old shape — a stand-up with
        # no domain declaration — is the archived journal
        # form (GR #2037): refused in contract form, with
        # nothing laid down.
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], [])
        assert found.status == "FAIL"
        assert found.fields["reason"] == "domain layer not declared"
        assert not root.exists()

    def test_guided_root_is_the_stated_default(self):
        assert guided_root() == Path.home() / "signal-deployment"

    def test_setup_cmd_guided_without_root_uses_the_default(self):
        default = self.tmp_path / "signal-deployment"
        ctx = SimpleNamespace(
            args=SimpleNamespace(
                root=None, guided=True, repos=R, agents="",
                port=8790, host=None, tz=None, flag_receiver=None,
                journal_dsn=DSN, domain_init=False),
            out=[])
        with mock.patch.object(commands.setup, "guided_root", return_value=default):
            status, fields = commands.setup_cmd(ctx)
        assert status == "PASS" and fields["ok"]
        assert (default / "deployment.json").is_file()
        assert (default / "muse.token").is_file()

if __name__ == "__main__":
    unittest.main()
