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
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove.wordban import WordClass, load_config, word_ban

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

OTHER = "speci" + "ated"
TWO_CLASS_CONFIG = CONFIG + (
    "\n[[class]]\n"
    'name = "the flagged buzzword"\n'
    'needles = [["speci", "ated"]]\n'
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


class ThreadedLoweringTests(unittest.TestCase):
    """The census lowers each file once and threads the one
    lowering to every class (GR #2682). The per-class count
    used to lower its text fresh on every call — a second
    derivation of an identical product, discarded the moment
    its class's count was taken."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_tree(Path(self._tmp.name), TWO_CLASS_CONFIG)

    def tearDown(self):
        self._tmp.cleanup()

    def test_census_threads_one_lowering_per_file(self):
        write(self.root, "tests/test_a.py", f"# the record {PAST} the supply\n")
        write(self.root, "docs/guide.md", f"# {PAST.upper()} and {OTHER}\n")
        write(self.root, "docs/plain.md", "# nothing stands here\n")
        plain = word_ban(self.root, None)
        calls = []
        real_count = WordClass.count

        def recording(owner, text, lowered=None):
            calls.append((text, lowered))
            if lowered is None:
                return real_count(owner, text)
            return real_count(owner, text, lowered)

        WordClass.count = recording
        try:
            wrapped = word_ban(self.root, None)
        finally:
            WordClass.count = real_count
        self.assertEqual(wrapped.status, plain.status)
        self.assertEqual(wrapped.fields, plain.fields)
        self.assertEqual(wrapped.lines, plain.lines)
        self.assertTrue(calls)
        self.assertTrue(all(lowered is not None for _, lowered in calls))
        by_text: dict[int, set[int]] = {}
        for text, lowered in calls:
            by_text.setdefault(id(text), set()).add(id(lowered))
        self.assertEqual(len(by_text), plain.fields["checked"])
        self.assertTrue(all(len(ids) == 1 for ids in by_text.values()))
        self.assertEqual(len(calls), plain.fields["checked"] * 2)

    def test_count_stands_from_the_threaded_lowering(self):
        entry = WordClass("a class", needles=("abc",))
        self.assertEqual(entry.count("zzz", lowered="abc abc"), 2)
        self.assertEqual(entry.count("ABC", lowered="zzz"), 0)
        self.assertEqual(entry.count("ABC"), 1)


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


def git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True
    )


class CarriedSetTests(unittest.TestCase):
    """GR #3037: in a repository the census reads the files
    the repository carries — an ignored machine-written
    copy (a render's output, an install's build copy) is
    set aside and stated, never judged as hand text; hand
    text the tree carries — tracked, or new and not yet
    added — is judged as before. (A tree git cannot list
    keeps the whole-walk form: the CensusTests above.)"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_tree(Path(self._tmp.name))
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "specimen@example.invalid")
        git(self.root, "config", "user.name", "Specimen")

    def tearDown(self):
        self._tmp.cleanup()

    def commit(self, *rels: str) -> None:
        git(self.root, "add", *rels)
        git(self.root, "commit", "-q", "-m", "specimen")

    def test_ignored_residue_is_set_aside_not_judged(self):
        write(self.root, ".gitignore", "site/\n")
        write(self.root, "docs/page.md", "clean hand text\n")
        self.commit(".gitignore", "docs/page.md")
        write(self.root, "site/render.html", f"the total was {PAST}\n")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["hits"], 0)
        self.assertTrue(
            any("not carried by it" in line for line in found.lines),
            found.lines,
        )
        self.assertFalse(
            any("render.html" in line for line in found.lines),
            found.lines,
        )

    def test_new_unadded_hand_text_is_judged(self):
        write(self.root, "docs/draft.md", f"the total was {PAST}\n")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("docs/draft.md" in line for line in found.lines),
            found.lines,
        )

    def test_tracked_hand_text_is_judged(self):
        write(self.root, "docs/page.md", f"the total was {PAST}\n")
        self.commit("docs/page.md")
        found = word_ban(self.root, None)
        self.assertEqual(found.status, "FAIL", found.lines)


if __name__ == "__main__":
    unittest.main()
