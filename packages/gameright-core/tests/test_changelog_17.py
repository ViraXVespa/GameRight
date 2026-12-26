from changelogkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import changelog as cl
from gameright.core import cli
from changelogkit import ENTRY_MINOR_SHIP, RESERVATIONS_TEXT, fake_board, make_repo, make_reserved_repo


class ReservedVersionGuardTests(unittest.TestCase):
    """Issue #1327: the releaser's reserved-version guard, judged at
    the assemble handler — the cutting act itself."""

    def _assemble(self, root: Path, version: str) -> tuple[int, str]:
        stream = io.StringIO()
        code = cli.main(
            ["doc", "changelog", "assemble", "--version", version,
             "--root", str(root)],
            stream=stream,
        )
        return code, stream.getvalue()

    def test_reserved_version_refused_while_conditions_unmet(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            before = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            with mock.patch.object(cl, "_gh_json", fake_board()):
                code, out = self._assemble(root, "0.4.0")
            self.assertNotEqual(code, 0, out)
            self.assertIn("assemble --version 0.4.0 is refused", out)
            self.assertIn("0.4.0 stands reserved", out)
            self.assertIn("Reserved for the handover", out)
            self.assertIn("unmet condition: issue #820 stands open", out)
            self.assertIn("open issues beyond #820", out)
            self.assertIn("nothing was assembled", out)
            # The refusal leaves the tree exactly as it stood.
            self.assertEqual(
                (root / "CHANGELOG.md").read_text(encoding="utf-8"), before
            )
            self.assertTrue(
                (root / "changelog" / "unreleased" / "0.2.0-guard.md").is_file()
            )

    def test_reserved_version_proceeds_when_conditions_read_met(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            board = fake_board(state820="CLOSED", open_numbers=())
            with mock.patch.object(cl, "_gh_json", board):
                code, out = self._assemble(root, "0.4.0")
            self.assertEqual(code, 0, out)
            self.assertIn("its conditions read met on the board", out)
            self.assertIn("## [0.4.0]", (root / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_reserved_version_proceeds_on_the_authors_word(self):
        lift = [{
            "author": {"login": "ViraXVespa"},
            "body": "On my word.\n\nReservation-Lift: 0.4.0\n",
        }]
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            with mock.patch.object(cl, "_gh_json", fake_board(comments=lift)):
                code, out = self._assemble(root, "0.4.0")
            self.assertEqual(code, 0, out)
            self.assertIn("lifted by the Author's word on the record", out)

    def test_a_lift_line_from_another_hand_does_not_lift(self):
        lift = [{
            "author": {"login": "someone-else"},
            "body": "Reservation-Lift: 0.4.0\n",
        }]
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            with mock.patch.object(cl, "_gh_json", fake_board(comments=lift)):
                code, out = self._assemble(root, "0.4.0")
            self.assertNotEqual(code, 0, out)
            self.assertIn("is refused", out)

    def test_reserved_version_refused_when_the_board_cannot_be_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            with mock.patch.object(cl, "_gh_json", lambda *args: None):
                code, out = self._assemble(root, "0.4.0")
            self.assertNotEqual(code, 0, out)
            self.assertIn("could not read its conditions", out)
            self.assertIn("Nothing was assembled", out)

    def test_unreserved_version_proceeds_with_no_board_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            calls = []

            def counting(*args):
                calls.append(args)
                return None

            with mock.patch.object(cl, "_gh_json", counting):
                code, out = self._assemble(root, "0.3.9")
            self.assertEqual(code, 0, out)
            self.assertEqual(calls, [])

    def test_an_unreadable_record_refuses_every_assembly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            (root / "changelog" / "reservations").write_text(
                "version: soon\n", encoding="utf-8"
            )
            code, out = self._assemble(root, "0.3.9")
            self.assertNotEqual(code, 0, out)
            self.assertIn("no version can be shown unreserved", out)

    def test_next_names_a_reserved_suggestion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.4.0-guard.md": ENTRY_MINOR_SHIP})
            (root / "CHANGELOG.md").write_text(
                "# Changelog\n\n## [0.3.8] - 2026-12-18\n\nEarlier.\n",
                encoding="utf-8",
            )
            (root / "changelog" / "mode").write_text(
                "mode: pooled\n", encoding="utf-8"
            )
            (root / "changelog" / "reservations").write_text(
                RESERVATIONS_TEXT, encoding="utf-8"
            )
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "next", "--root", str(root)],
                stream=stream,
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("suggested next version: 0.4.0", out)
            self.assertIn("note: 0.4.0 stands reserved", out)


if __name__ == "__main__":
    unittest.main()
