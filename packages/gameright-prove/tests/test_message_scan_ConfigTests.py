import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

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
