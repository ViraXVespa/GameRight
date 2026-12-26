"""One publish token per deployment (GR #1659).

Setup issues one bearer. ``signal token issue`` refuses, and
names the reason. The serve loads its token table once, at
start (``publish.serve_domain`` constructs one ``TokenStore``
and passes that object to the handler). A name written into
the file after that load is not in the table the process
holds: the handler refuses it until a new ``TokenStore``
reads the file. This test does not start a live serve, and
it does not print a token.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.commands import token_cmd  # noqa: E402
from gameright.signal.setup import ONE_TOKEN_REASON, run_setup  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
import unittest
import tempfile

R = "ViraXVespa/GameRight"

class OneTokenTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_token_issue_refuses_and_mints_nothing(self):
        ctx = SimpleNamespace(
            args=SimpleNamespace(
                action="issue", agent="page", tokens=None, deployment=None),
            out=[])
        status, fields = token_cmd(ctx)
        assert status == "FAIL"
        assert fields["reason"] == "one publish token per deployment"
        assert "token" not in fields
        assert ctx.out == [ONE_TOKEN_REASON]
        assert not (self.tmp_path / "tokens.json").exists()

    def test_a_name_issued_after_the_table_loads_is_refused(self):
        # The serve's load: one TokenStore, read at construction,
        # held for the life of the handler. A second store is the
        # other process that writes the file after that start.
        # (The refusal's route-level proof stood over the journal
        # serve's handler until GR #2024 retired that serve; the
        # domain serve constructs its one TokenStore in the same
        # form — serve_domain — and the held table's semantics,
        # this test's subject, are the store's own.)
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], [])
        assert found.status == "PASS"
        assert found.fields["agents"] == ["orchestrator"]
        loaded = TokenStore(root / "tokens.json")
        original = _bearer_from_setup(found.lines)
        assert loaded.verify(original) == "orchestrator"

        later = TokenStore(root / "tokens.json")
        minted = later.issue("page")
        assert loaded.verify(minted) is None
        assert loaded.agents() == ["orchestrator"]
        assert loaded.verify(original) == "orchestrator"

        # A process that loads the table again sees the name.
        # The serve that already started does not.
        reloaded = TokenStore(root / "tokens.json")
        assert reloaded.verify(minted) == "page"
        assert reloaded.verify(original) == "orchestrator"


def _bearer_from_setup(lines: list[str]) -> str:
    for line in lines:
        if line.strip().startswith("orchestrator:"):
            return line.split(":", 1)[1].strip()
    raise AssertionError("setup did not show the one bearer")


if __name__ == "__main__":
    unittest.main()
