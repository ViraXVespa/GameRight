"""Repeated-sentence sweep tests (issue #282): the demo's
docs-size --dupes carried into prove — sameness under the demo's
normalization, the confession discipline, and the refusals."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove.prove import doc_dupes


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


RULE = (
    "Every standing rule has exactly one canonical home, with "
    "pointers — never copies — everywhere else in the tree."
)
RULE_NORM = (
    "every standing rule has exactly one canonical home with "
    "pointers never copies everywhere else in the tree"
)


class DocDupesTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def allow(self, entries):
        write(
            self.root,
            "design/doc-dupes-allow.json",
            json.dumps(entries),
        )

    def test_repeat_across_two_docs_fails_and_names_both_homes(self):
        write(self.root, "design/a.md", f"Intro.\n\n{RULE}\n")
        write(self.root, "docs/b.md", f"Other words first.\n\n{RULE}\n")
        found = doc_dupes(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["repeated"], 1)
        self.assertEqual(found.fields["unconfessed"], 1)
        row = next(line for line in found.lines if line.startswith("  ["))
        self.assertIn("design/a.md:3", row)
        self.assertIn("docs/b.md:3", row)
        self.assertIn(RULE_NORM[:90], row)

    def test_repeat_inside_one_doc_is_not_a_finding(self):
        write(self.root, "design/a.md", f"{RULE}\n\n{RULE}\n")
        found = doc_dupes(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["repeated"], 0)

    def test_normalization_washes_case_punctuation_and_furniture(self):
        write(
            self.root,
            "design/a.md",
            "EVERY STANDING RULE HAS EXACTLY ONE CANONICAL HOME, "
            "WITH POINTERS — NEVER COPIES — EVERYWHERE ELSE IN THE TREE!\n",
        )
        write(self.root, "docs/b.md", f"- **{RULE}**\n")
        found = doc_dupes(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["repeated"], 1)

    def test_short_repeats_are_not_compared(self):
        write(self.root, "design/a.md", "See the guide for details.\n")
        write(self.root, "docs/b.md", "See the guide for details.\n")
        found = doc_dupes(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["repeated"], 0)

    def test_min_chars_moves_the_bar(self):
        write(self.root, "design/a.md", "See the guide for the full details here.\n")
        write(self.root, "docs/b.md", "See the guide for the full details here.\n")
        self.assertEqual(doc_dupes(self.root).fields["repeated"], 0)
        found = doc_dupes(self.root, min_chars=20)
        self.assertEqual(found.fields["repeated"], 1)

    def test_fenced_code_is_not_prose(self):
        write(self.root, "design/a.md", f"```\n{RULE}\n```\n")
        write(self.root, "docs/b.md", f"~~~\n{RULE}\n~~~\n")
        found = doc_dupes(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["repeated"], 0)

    def test_confessed_repeat_stands_resolved_as_info(self):
        write(self.root, "design/a.md", f"{RULE}\n")
        write(self.root, "docs/b.md", f"{RULE}\n")
        self.allow(
            [{"sentence": RULE, "why": "Quoted verbatim in both doors on purpose."}]
        )
        found = doc_dupes(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["confessed"], 1)
        self.assertEqual(found.fields["unconfessed"], 0)
        row = next(line for line in found.lines if "why:" in line)
        self.assertIn("Quoted verbatim in both doors on purpose.", row)

    def test_confession_matches_the_printed_normalized_sentence(self):
        # The report prints the normalized sentence; an allow entry
        # pasted from the report must confess it.
        write(self.root, "design/a.md", f"{RULE}\n")
        write(self.root, "docs/b.md", f"{RULE}\n")
        self.allow([{"sentence": RULE_NORM, "why": "Deliberate."}])
        found = doc_dupes(self.root)
        self.assertEqual(found.fields["confessed"], 1)

    def test_stale_allow_entry_fails(self):
        write(self.root, "design/a.md", "Nothing repeated here at all, truly.\n")
        self.allow([{"sentence": RULE, "why": "Was repeated once."}])
        found = doc_dupes(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stale"], 1)
        self.assertTrue(any("stale allow entry" in line for line in found.lines))

    def test_allow_entry_without_why_is_refused(self):
        write(self.root, "design/a.md", f"{RULE}\n")
        self.allow([{"sentence": RULE}])
        found = doc_dupes(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "allow-file")
        self.assertIn('has no "why"', found.lines[0])

    def test_allow_entry_without_sentence_is_refused(self):
        write(self.root, "design/a.md", f"{RULE}\n")
        self.allow([{"why": "No sentence named."}])
        found = doc_dupes(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "allow-file")
        self.assertIn('has no "sentence"', found.lines[0])

    def test_unreadable_allow_file_is_refused_in_plain_words(self):
        write(self.root, "design/a.md", f"{RULE}\n")
        write(self.root, "design/doc-dupes-allow.json", "{not json")
        found = doc_dupes(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "allow-file")
        self.assertIn("cannot be read as JSON", found.lines[0])

    def test_no_docs_is_info_never_a_vacuous_pass(self):
        found = doc_dupes(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["files"], 0)

    def test_missing_root_degrades_to_info(self):
        self.assertEqual(doc_dupes(self.root / "gone").status, "INFO")

    def test_bad_min_chars_refused(self):
        write(self.root, "design/a.md", f"{RULE}\n")
        found = doc_dupes(self.root, min_chars=0)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-min-chars")

    def test_changelog_docs_are_skipped_like_the_size_sweep(self):
        write(self.root, "design/changelog/2026.md", f"{RULE}\n")
        write(self.root, "design/a.md", f"{RULE}\n")
        found = doc_dupes(self.root)
        self.assertEqual(found.fields["files"], 1)
        self.assertEqual(found.fields["repeated"], 0)

    def test_line_number_is_the_sentences_first_line(self):
        write(self.root, "design/a.md", f"One.\nTwo.\n{RULE}\n")
        write(self.root, "docs/b.md", f"{RULE}\n")
        found = doc_dupes(self.root)
        row = next(line for line in found.lines if line.startswith("  ["))
        self.assertIn("design/a.md:3", row)
        self.assertIn("docs/b.md:1", row)


if __name__ == "__main__":
    unittest.main()
