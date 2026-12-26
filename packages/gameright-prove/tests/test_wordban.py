"""Prove word-ban tests (issue #1900): the banned-word
census over a tree's hand text — the config's classes and
terrains, the judged/reported/excluded split, and the
verdicts.

The banned stem is never written literally in this file:
it is assembled at runtime from fragments, exactly as the
module under test assembles its needles, and the tests
assert the assembled form never appears in the check's own
output — a report about a hit must not become a fresh
carrier.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove.wordban import load_config, word_ban

# The stem, in pieces. No assembled form stands in this file.
STEM = "den" + "ominat"
PAST = STEM + "ed"
NOUN = STEM + "ion"
CLASS_NAME = "the banned word family"

CONFIG = (
    'excludes = ["records/*", "generated/*"]\n'
    "\n"
    "[[class]]\n"
    f'name = "{CLASS_NAME}"\n'
    'needles = [["den", "ominat"]]\n'
    'reports = ["packages/*/tests/*", "docs/manual.md"]\n'
)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def make_tree(root: Path, config: str = CONFIG) -> Path:
    write(root, "design/word-ban.toml", config)
    return root


class CensusTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_clean_tree_passes(self):
        write(self.root, "tests/test_a.py", "# the record named the supply\n")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["hits"], 0)

    def test_planted_specimen_in_judged_text_fails(self):
        write(self.root, "tests/test_a.py", f"# the record {PAST} the supply\n")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["hits"], 1)
        self.assertEqual(found.fields["files"], 1)
        joined = "\n".join(found.lines)
        self.assertIn("tests/test_a.py", joined)
        self.assertIn(CLASS_NAME, joined)

    def test_hit_names_never_carry_the_string(self):
        write(self.root, "docs/guide.md", f"The {NOUN} stands.\n")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines).lower()
        self.assertNotIn(STEM, joined)

    def test_matching_is_case_insensitive(self):
        write(self.root, "tests/test_a.py", f"# {PAST.upper()} once\n")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "FAIL")

    def test_reported_ground_is_censused_not_failed(self):
        write(self.root, "packages/gameright-x/tests/test_b.py", f"# {PAST}\n")
        write(self.root, "docs/manual.md", f"# {PAST} and {PAST}\n")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["hits"], 0)
        self.assertEqual(found.fields["reported"], 3)
        joined = "\n".join(found.lines)
        self.assertIn("reported", joined)
        self.assertIn("docs/manual.md", joined)

    def test_excluded_ground_is_never_read(self):
        write(self.root, "records/banked.json", f'{{"text": "{PAST}"}}\n')
        write(self.root, "generated/catalog.md", f"# {PAST}\n")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["hits"], 0)
        self.assertEqual(found.fields["reported"], 0)

    def test_judges_patterns_narrow_the_class(self):
        config = (
            "[[class]]\n"
            f'name = "{CLASS_NAME}"\n'
            'needles = [["den", "ominat"]]\n'
            'judges = ["docs/*"]\n'
        )
        make_tree(self.root, config)
        write(self.root, "tests/test_a.py", f"# {PAST}\n")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "PASS")
        write(self.root, "docs/guide.md", f"# {PAST}\n")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "FAIL")

    def test_a_failure_prints_the_class_reason(self):
        config = CONFIG + 'reason = "say named instead"\n'
        make_tree(self.root, config)
        write(self.root, "tests/test_a.py", f"# the record {PAST} the supply\n")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("say named instead", joined)
        self.assertNotIn(STEM, joined.lower())

    def test_no_config_stands_info(self):
        bare = Path(self._tmp.name) / "bare"
        bare.mkdir()
        write(bare, "tests/test_a.py", f"# {PAST}\n")
        found = word_ban(bare, None)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checked"], 0)

    def test_named_config_missing_refuses(self):
        found = word_ban(self.root, "design/nope.toml")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "config-missing")

    def test_malformed_config_refuses_whole(self):
        make_tree(self.root, "[[class]]\nneedles = [[1, 2]]\n")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "config-invalid")


class ConfigTests(unittest.TestCase):
    def load(self, text: str):
        with tempfile.TemporaryDirectory() as tmp:
            path = write(Path(tmp), "word-ban.toml", text)
            return load_config(path)

    def test_fragment_needles_join_at_load(self):
        classes, _, problems = self.load(CONFIG)
        self.assertEqual(problems, [])
        self.assertEqual(len(classes), 1)
        self.assertEqual(classes[0].needles, (STEM,))
        self.assertEqual(classes[0].reports, ("packages/*/tests/*", "docs/manual.md"))

    def test_reason_defaults_empty_and_reads_when_present(self):
        classes, _, problems = self.load(CONFIG)
        self.assertEqual(problems, [])
        self.assertEqual(classes[0].reason, "")
        classes, _, problems = self.load(CONFIG + 'reason = "a plain why"\n')
        self.assertEqual(problems, [])
        self.assertEqual(classes[0].reason, "a plain why")

    def test_a_non_string_reason_is_a_problem(self):
        _, _, problems = self.load(CONFIG + "reason = 3\n")
        self.assertTrue(problems)

    def test_a_class_without_a_name_refuses(self):
        _, _, problems = self.load('[[class]]\nneedles = ["x"]\n')
        self.assertTrue(problems)

    def test_a_class_without_needles_refuses(self):
        _, _, problems = self.load('[[class]]\nname = "named"\n')
        self.assertTrue(problems)

    def test_bad_toml_is_a_problem(self):
        _, _, problems = self.load("[[class]\n")
        self.assertTrue(problems)


if __name__ == "__main__":
    unittest.main()
