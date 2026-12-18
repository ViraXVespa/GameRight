"""The public-surface sweep (issue #676): the pure
core's shape classification, its excision and the
independent verification, the clone+grep history read,
and the handler driven through a fake ``gh`` seam — no
test touches a live repo's public surfaces, by the
feature's own boundary.

The fixture texts are the hand sweep's shapes of
2026-12-14 in miniature: a grant standing alone as its
own paragraph, a grant section under its heading, a
grant woven into a sentence, and a ruling record
reciting the grant it records.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import sweepcut, sweepcore, sweepgrep
from gameright.core.registry import Registry
from gameright.core import definitions

GRANT = "You have my blanket approval for the Lantern archive."
RECORD = "blanket approval for the Lantern archive and the Beacon archive, as well"
CORPUS = f"grant\t{GRANT}\nrecord\t{RECORD}\n"
PATTERNS, PROBLEM = sweepcore.parse_patterns(CORPUS)
assert not PROBLEM


def plan(text):
    return sweepcore.classify_item(text, PATTERNS)


class CorpusTests(unittest.TestCase):
    def test_parses_tagged_lines_and_skips_comments(self):
        patterns, problem = sweepcore.parse_patterns("# a note\n\ngrant\tfoo bar\nrecord\tbaz\n")
        self.assertEqual(problem, "")
        self.assertEqual([(p.tag, p.text) for p in patterns], [("grant", "foo bar"), ("record", "baz")])

    def test_refuses_an_untagged_line(self):
        _, problem = sweepcore.parse_patterns("just some words\n")
        self.assertIn("Nothing was swept", problem)

    def test_refuses_an_unknown_tag(self):
        _, problem = sweepcore.parse_patterns("maybe\tfoo\n")
        self.assertIn("Nothing was swept", problem)

    def test_refuses_an_empty_corpus(self):
        _, problem = sweepcore.parse_patterns("# only a comment\n")
        self.assertIn("no patterns", problem)

    def test_a_class_line_enables_and_is_not_a_pattern(self):
        patterns, classes, problem = sweepcore.parse_corpus(
            f"class\tcredential-shaped\ngrant\t{GRANT}\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(classes, ["credential-shaped"])
        self.assertEqual([(p.tag, p.text) for p in patterns], [("grant", GRANT)])

    def test_parse_patterns_reads_past_a_class_line(self):
        patterns, problem = sweepcore.parse_patterns(
            f"class\tcredential-shaped\ngrant\t{GRANT}\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual([(p.tag, p.text) for p in patterns], [("grant", GRANT)])

    def test_a_class_line_naming_no_shipped_class_refuses(self):
        _, _, problem = sweepcore.parse_corpus("class\tmade-up-class\ngrant\tfoo\n")
        self.assertIn("does not ship", problem)
        self.assertIn("Nothing was swept", problem)

    def test_a_class_line_alone_names_no_patterns(self):
        _, _, problem = sweepcore.parse_corpus("class\tcredential-shaped\n")
        self.assertIn("no patterns", problem)


class ClassifyTests(unittest.TestCase):
    def test_standalone_paragraph_is_a_block_and_excises(self):
        text = f"First paragraph stands.\n\n{GRANT}\n\nLast paragraph stands.\n"
        result = plan(text)
        self.assertEqual([b.shape for b in result.blocks], ["block"])
        self.assertEqual(result.new_text, "First paragraph stands.\n\nLast paragraph stands.\n")
        self.assertEqual(sweepcut.verify_excision(text, result.new_text, result.removed), "")

    def test_grant_section_under_its_heading_excises_whole(self):
        text = f"Intro stands.\n\n## Authorization\n\n{GRANT}\n\n## Next\n\nBody stands.\n"
        result = plan(text)
        self.assertEqual([b.shape for b in result.blocks], ["block"])
        self.assertEqual(result.new_text, "Intro stands.\n\n## Next\n\nBody stands.\n")
        self.assertEqual(sweepcut.verify_excision(text, result.new_text, result.removed), "")

    def test_heading_directly_over_the_grant_excises_whole(self):
        text = f"## Authorization\n{GRANT}\n\nBody stands.\n"
        result = plan(text)
        self.assertEqual([b.shape for b in result.blocks], ["block"])
        self.assertEqual(result.new_text, "Body stands.\n")
        self.assertEqual(sweepcut.verify_excision(text, result.new_text, result.removed), "")

    def test_block_at_the_end_drops_the_seam_blank(self):
        text = f"Body stands.\n\n{GRANT}\n"
        result = plan(text)
        self.assertEqual(result.new_text, "Body stands.\n")
        self.assertEqual(sweepcut.verify_excision(text, result.new_text, result.removed), "")

    def test_woven_clause_is_queued_and_never_excised(self):
        text = f"The body quoted it — \"{GRANT}\" — and the work proceeded at once.\n"
        result = plan(text)
        self.assertEqual([b.shape for b in result.blocks], ["woven"])
        self.assertEqual(result.new_text, text)
        self.assertEqual(result.removed, [])

    def test_record_hit_is_queued_even_standing_alone(self):
        text = f"Her words: \"You have my {RECORD}.\"\n"
        result = plan(text)
        self.assertEqual([b.shape for b in result.blocks], ["record"])
        self.assertEqual(result.new_text, text)

    def test_record_in_a_paragraph_holds_a_grant_there_too(self):
        text = f"{GRANT} Recorded under her ruling: \"{RECORD}.\"\n"
        result = plan(text)
        self.assertEqual([b.shape for b in result.blocks], ["record"])
        self.assertEqual(result.new_text, text)

    def test_block_and_woven_in_one_item_excise_only_the_block(self):
        woven = f"The desk quoted \"{GRANT}\" and went on."
        text = f"{GRANT}\n\n{woven}\n"
        result = plan(text)
        self.assertEqual([b.shape for b in result.blocks], ["block", "woven"])
        self.assertEqual(result.new_text, f"{woven}\n")
        self.assertEqual(sweepcut.verify_excision(text, result.new_text, result.removed), "")

    def test_no_hits_no_blocks(self):
        result = plan("Nothing to see here.\n")
        self.assertEqual(result.blocks, [])
        self.assertEqual(result.new_text, "Nothing to see here.\n")


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.text = f"First paragraph stands.\n\n{GRANT}\n\nLast paragraph stands.\n"
        self.result = plan(self.text)

    def test_a_verified_excision_passes(self):
        self.assertEqual(
            sweepcut.verify_excision(self.text, self.result.new_text, self.result.removed), ""
        )

    def test_an_altered_character_outside_the_spans_fails(self):
        tampered = self.result.new_text.replace("First", "F1rst")
        problem = sweepcut.verify_excision(self.text, tampered, self.result.removed)
        self.assertIn("altered", problem)

    def test_a_dropped_content_line_fails(self):
        tampered = self.result.new_text.replace("Last paragraph stands.\n", "")
        problem = sweepcut.verify_excision(self.text, tampered, self.result.removed)
        self.assertNotEqual(problem, "")

    def test_an_extra_blank_at_the_seam_fails(self):
        tampered = self.result.new_text.replace("\n\nLast", "\n\n\nLast")
        problem = sweepcut.verify_excision(self.text, tampered, self.result.removed)
        self.assertIn("blank gap", problem)


class CloneGrepTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.clone = Path(self.tmp.name) / "clone"
        self.clone.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        (self.clone / "notes.md").write_text(f"At the tip: {GRANT}\n", encoding="utf-8")
        (self.clone / "old.md").write_text(f"Removed later: {GRANT}\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "first")
        (self.clone / "old.md").unlink()
        (self.clone / "notes.md").write_text("Clean now.\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "second")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.clone), *args], check=True, capture_output=True)

    def test_tip_grep_without_history_reads_the_tip_only(self):
        (self.clone / "notes.md").write_text(f"Again: {GRANT}\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "third")
        hits, problem = sweepgrep.grep_clone(self.clone, PATTERNS, history=False)
        self.assertEqual(problem, "")
        self.assertEqual([(h.where, h.path) for h in hits], [("tip", "notes.md")])

    def test_history_grep_finds_what_the_tip_no_longer_carries(self):
        hits, problem = sweepgrep.grep_clone(self.clone, PATTERNS, history=True)
        self.assertEqual(problem, "")
        self.assertTrue(all(h.where != "tip" for h in hits))  # the tip stands clean
        history_paths = {h.path for h in hits}
        self.assertEqual(history_paths, {"old.md", "notes.md"})

    def test_a_non_clone_refuses_in_plain_words(self):
        _, problem = sweepgrep.grep_clone(Path(self.tmp.name), PATTERNS, history=True)
        self.assertIn("not a git clone", problem)


