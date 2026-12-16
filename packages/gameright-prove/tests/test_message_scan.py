"""Prove message-scan tests (issue #839): the armed-string
judgement over commit messages — the built-in registry, the
adopter config, the per-commit verdicts, and the CLI dispatch.

The refused strings are never written literally in this file
either: the armed forms are assembled at runtime from fragments,
exactly as the module under test assembles its needles, and the
tests assert the assembled forms never appear in the check's own
output — a report about a hit must not become a fresh carrier.
"""
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.prove.messagescan import (
    default_classes,
    load_config_classes,
    message_scan,
    redact,
    scan_message,
)
# The words, in pieces. No assembled form stands in this file.
_VERB = "sk" + "ip"
_SHORT = "c" + "i"
_LONG = "act" + "ions"
_NEG = "n" + "o"
_FIELD = "che" + "cks"
_AFFIRM = "tr" + "ue"

BRACKETED = "[" + _VERB + " " + _SHORT + "]"
BRACKETED_LONG = "[" + _LONG + " " + _VERB + "]"
BRACKETED_NEGATED = "[" + _NEG + " " + _SHORT + "]"
TRAILER = _VERB + "-" + _FIELD + ": " + _AFFIRM
BRACKETED_CLASS = "CI-skip directive, bracketed form"
TRAILER_CLASS = "CI-skip directive, trailer form"


def git(root: Path, *argv: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *argv],
        check=True, capture_output=True, text=True,
    )
    return proc.stdout.strip()


def make_repo(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q")
    git(root, "config", "user.name", "Scan Tests")
    git(root, "config", "user.email", "scan-tests@example.invalid")
    return root


def commit(root: Path, subject: str, body: str | None = None) -> str:
    argv = ["commit", "-q", "--allow-empty", "-m", subject]
    if body is not None:
        argv += ["-m", body]
    git(root, *argv)
    return git(root, "rev-parse", "HEAD")


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class RegistryTests(unittest.TestCase):
    """The built-in classes, judged as pure message reads."""

    def test_bracketed_forms_hit(self):
        classes = default_classes()
        for form in (
            BRACKETED,
            "[" + _SHORT + " " + _VERB + "]",
            BRACKETED_LONG,
            "[" + _VERB + " " + _LONG + "]",
            BRACKETED_NEGATED,
        ):
            self.assertEqual(
                scan_message(f"Change things {form}", classes),
                [BRACKETED_CLASS],
                form,
            )

    def test_bracketed_form_is_case_insensitive(self):
        self.assertEqual(
            scan_message("Change " + BRACKETED.upper(), default_classes()),
            [BRACKETED_CLASS],
        )

    def test_trailer_form_hits_standing_as_a_line(self):
        message = "Change things\n\n" + TRAILER + "\n"
        self.assertEqual(scan_message(message, default_classes()), [TRAILER_CLASS])

    def test_trailer_form_mid_sentence_does_not_hit(self):
        message = "Document the " + TRAILER + " spelling in prose"
        self.assertEqual(scan_message(message, default_classes()), [])

    def test_clean_message_carries_nothing(self):
        self.assertEqual(
            scan_message("Fix the parser's edge case\n\nDetails follow.", default_classes()),
            [],
        )

    def test_redact_replaces_the_span_with_its_class(self):
        out = redact("Fix " + BRACKETED + " handling", default_classes())
        self.assertIn("<refused: " + BRACKETED_CLASS + ">", out)
        self.assertNotIn(BRACKETED.lower(), out.lower())

    def test_redact_covers_the_trailer_line(self):
        out = redact("Change\n\n" + TRAILER, default_classes())
        self.assertIn("<refused: " + TRAILER_CLASS + ">", out)
        self.assertNotIn(TRAILER.lower(), out.lower())


class ConfigTests(unittest.TestCase):
    """The adopter config: fragment needles, literals, refusals."""

    def load(self, text: str):
        with tempfile.TemporaryDirectory() as tmp:
            path = write(Path(tmp), "message-scan.toml", text)
            return load_config_classes(path)

    def test_fragment_needles_join_at_load(self):
        classes, include_defaults, problems = self.load(
            '[[class]]\nname = "joined class"\nneedles = [["fr", "agments"]]\n'
        )
        self.assertEqual(problems, [])
        self.assertTrue(include_defaults)
        self.assertEqual(classes[0].needles, ("fragments",))
        self.assertEqual(scan_message("carrying fragments here", classes), ["joined class"])

    def test_literal_needles_are_lowercased(self):
        classes, _, problems = self.load(
            '[[class]]\nname = "loud class"\nneedles = ["LOUDWORD"]\n'
        )
        self.assertEqual(problems, [])
        self.assertEqual(scan_message("a loudword appears", classes), ["loud class"])

    def test_include_defaults_false_is_a_ruling(self):
        _, include_defaults, problems = self.load("include_defaults = false\n")
        self.assertEqual(problems, [])
        self.assertFalse(include_defaults)

    def test_line_patterns_compile_case_insensitively(self):
        classes, _, problems = self.load(
            '[[class]]\nname = "signed"\nline_patterns = ["^signed-off-by:"]\n'
        )
        self.assertEqual(problems, [])
        self.assertEqual(
            scan_message("Change\n\nSigned-Off-By: A U Thor", classes), ["signed"]
        )

    def test_a_class_without_a_name_refuses(self):
        _, _, problems = self.load('[[class]]\nneedles = ["x"]\n')
        self.assertTrue(any("name" in problem for problem in problems))

    def test_a_class_that_judges_nothing_refuses(self):
        _, _, problems = self.load('[[class]]\nname = "empty"\n')
        self.assertTrue(any("judges nothing" in problem for problem in problems))

    def test_a_bad_needle_type_refuses(self):
        _, _, problems = self.load('[[class]]\nname = "bad"\nneedles = [42]\n')
        self.assertTrue(problems)

    def test_a_bad_regex_refuses(self):
        _, _, problems = self.load('[[class]]\nname = "bad"\nline_patterns = ["(["]\n')
        self.assertTrue(any("does not compile" in problem for problem in problems))

    def test_malformed_toml_refuses(self):
        _, _, problems = self.load("this is = = not toml\n")
        self.assertTrue(problems)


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
