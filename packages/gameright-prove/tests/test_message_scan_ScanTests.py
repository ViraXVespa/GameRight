import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli
from gameright.prove.messagescan import (
    default_classes,
    load_config_classes,
    message_scan,
    redact,
    scan_message,
)
from test_message_scan_ConfigTests import BRACKETED, BRACKETED_CLASS, TRAILER, TRAILER_CLASS, commit, make_repo, write


class ScanTests(unittest.TestCase):
    """The builder over real histories in temp repos."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_repo(Path(self._tmp.name) / "tree")

    def tearDown(self):
        self._tmp.cleanup()

    def test_clean_head_commit_passes(self):
        commit(self.root, "A tidy change")
        found = message_scan(self.root, None, None)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checked"], 1)
        self.assertEqual(found.fields["refused"], 0)

    def test_armed_head_commit_fails_and_names_its_class_only(self):
        commit(self.root, "A tidy change")
        commit(self.root, "Land it " + BRACKETED, "with details")
        found = message_scan(self.root, None, None)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["checked"], 1)
        self.assertEqual(found.fields["refused"], 1)
        joined = "\n".join(found.lines)
        self.assertIn(BRACKETED_CLASS, joined)
        self.assertNotIn(BRACKETED.lower(), joined.lower())
        self.assertIn("<refused: " + BRACKETED_CLASS + ">", joined)

    def test_default_range_judges_the_head_commit_alone(self):
        commit(self.root, "Old change " + BRACKETED)
        commit(self.root, "A tidy change")
        found = message_scan(self.root, None, None)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checked"], 1)

    def test_a_named_range_judges_every_commit_it_names(self):
        commit(self.root, "Old change " + BRACKETED)
        commit(self.root, "A tidy change")
        found = message_scan(self.root, "HEAD", None)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["checked"], 2)
        self.assertEqual(found.fields["refused"], 1)

    def test_a_pr_range_judges_only_the_incoming_commits(self):
        base = commit(self.root, "Base change " + BRACKETED)
        commit(self.root, "Incoming change")
        found = message_scan(self.root, base + "..HEAD", None)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checked"], 1)

    def test_trailer_in_a_body_fails(self):
        commit(self.root, "A tidy change", TRAILER)
        found = message_scan(self.root, None, None)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(TRAILER_CLASS, "\n".join(found.lines))

    def test_an_empty_range_is_info_never_a_vacuous_pass(self):
        commit(self.root, "A tidy change")
        found = message_scan(self.root, "HEAD..HEAD", None)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checked"], 0)

    def test_an_unreadable_range_refuses_in_plain_words(self):
        commit(self.root, "A tidy change")
        found = message_scan(self.root, "no-such-ref...HEAD", None)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "range-unreadable")

    def test_a_missing_root_is_info(self):
        found = message_scan(self.root / "absent", None, None)
        self.assertEqual(found.status, "INFO")

    def test_adopter_classes_judge_beside_the_built_ins(self):
        write(
            self.root,
            "design/message-scan.toml",
            '[[class]]\nname = "the freeze word"\nneedles = [["fr", "eeze"]]\n',
        )
        commit(self.root, "Announce the freeze today")
        found = message_scan(self.root, None, None)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["classes"], 3)
        self.assertIn("the freeze word", "\n".join(found.lines))

    def test_include_defaults_false_leaves_only_the_adopters_classes(self):
        write(
            self.root,
            "design/message-scan.toml",
            'include_defaults = false\n\n[[class]]\n'
            'name = "the freeze word"\nneedles = [["fr", "eeze"]]\n',
        )
        commit(self.root, "Land it " + BRACKETED)
        found = message_scan(self.root, None, None)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["classes"], 1)

    def test_a_malformed_config_judges_nothing(self):
        write(self.root, "design/message-scan.toml", "this is = = not toml\n")
        commit(self.root, "A tidy change")
        found = message_scan(self.root, None, None)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "config-invalid")

    def test_a_named_missing_config_judges_nothing(self):
        commit(self.root, "A tidy change")
        found = message_scan(self.root, None, "design/absent.toml")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "config-missing")


class DispatchTests(unittest.TestCase):
    """The command dispatches through the CLI: the same surface
    the shell and the build pipeline see."""

    def run_cli(self, argv):
        with tempfile.TemporaryDirectory() as log_root:
            stream = io.StringIO()
            code = cli.main(argv, stream=stream, log_root=Path(log_root))
        return code, stream.getvalue().splitlines()

    def test_message_scan_dispatches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp) / "tree")
            commit(root, "A tidy change")
            code, lines = self.run_cli(
                ["prove", "message-scan", "--root", str(root)]
            )
            self.assertEqual(code, 0)
            self.assertTrue(lines[-1].startswith("RESULT PASS"), lines[-1])
            commit(root, "Land it " + BRACKETED)
            code, lines = self.run_cli(
                ["prove", "message-scan", "--root", str(root)]
            )
            self.assertEqual(code, 1)
            self.assertTrue(lines[-1].startswith("RESULT FAIL"), lines[-1])
            joined = "\n".join(lines)
            self.assertNotIn(BRACKETED.lower(), joined.lower())


if __name__ == "__main__":
    unittest.main()
