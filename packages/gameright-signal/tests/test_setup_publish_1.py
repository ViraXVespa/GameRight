from __future__ import annotations
from setuppublishkit import *  # noqa: F401,F403
from pathlib import Path
from gameright.signal.journal import SqliteJournal, open_journal  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
from gameright.signal.setup import load_deployment, run_setup  # noqa: E402
import unittest
import tempfile
from setuppublishkit import R, _token_from_output
from test_setup_publish_2 import SetupPublish_part2
from test_setup_publish_3 import SetupPublish_part3


class SetupPublishTests(unittest.TestCase, SetupPublish_part2, SetupPublish_part3):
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
