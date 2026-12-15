"""Tests for caption-correspondence (issue #640).

The check is pinned both ways over throwaway artefacts: a
population in full correspondence passes; each mismatch shape
— blank, mismatch, unpresented, undenominated (population
mode only), duplicate — fails with the card named. The
extraction pins pin the rendered-text contract: whitespace
collapsed, block boundaries as word boundaries, script/style
never rendered text, a nested card's text counting toward
its ancestors. The refusal pins: an unreadable named input
fails in plain words, and a run examining no cards is INFO,
never a vacuous pass.
"""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from gameright.core import cli
from gameright.prove.captioncorr import caption_correspondence


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


PAGE = """<html><body>
<section data-card="a"><h2>Heading</h2><p>Body   text
   over lines.</p></section>
<section data-card="b">Inline <b>bold</b> word.</section>
<div data-card="c"><script>var not_rendered = 1;</script></div>
</body></html>
"""


class CaptionCorrTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.page = write(self.root, "page.html", PAGE)

    def denominations(self, entries) -> Path:
        return write(self.root, "denom.json", json.dumps(entries))

    def test_full_correspondence_passes(self):
        denom = self.denominations([
            {"card": "a", "text": "Heading Body text over lines."},
            {"card": "b", "text": "Inline bold word."},
            {"card": "c", "text": ""},
        ])
        found = caption_correspondence(self.page, denom)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["mismatches"], 0)
        self.assertEqual(found.fields["cards"], 3)

    def test_blank_card_fails_and_is_named(self):
        denom = self.denominations([
            {"card": "a", "text": "Heading Body text over lines."},
            {"card": "c", "text": "The caption that should stand here"},
        ])
        found = caption_correspondence(self.page, denom)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["blank"], 1)
        self.assertTrue(any("card c: presented blank" in line
                            for line in found.lines))

    def test_mismatch_shows_both_texts(self):
        denom = self.denominations([{"card": "b", "text": "Other words."}])
        found = caption_correspondence(self.page, denom)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["mismatch"], 1)
        self.assertTrue(any('denominated "Other words."' in line
                            and 'rendered "Inline bold word."' in line
                            for line in found.lines))

    def test_unpresented_card_fails(self):
        denom = self.denominations([{"card": "ghost", "text": "Boo."}])
        found = caption_correspondence(self.page, denom)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unpresented"], 1)

    def test_undenominated_only_in_population_mode(self):
        denom = self.denominations([
            {"card": "a", "text": "Heading Body text over lines."},
            {"card": "b", "text": "Inline bold word."},
            {"card": "c", "text": ""},
        ])
        plain = caption_correspondence(self.page, denom)
        self.assertEqual(plain.status, "PASS")
        write(self.root, "page.html", PAGE.replace(
            "</body>", '<div data-card="stray">Unlisted</div></body>'))
        gated = caption_correspondence(self.page, denom, population=True)
        self.assertEqual(gated.status, "FAIL")
        self.assertEqual(gated.fields["undenominated"], 1)
        self.assertEqual(gated.fields["cards"], 4)

    def test_duplicate_identity_fails(self):
        denom = self.denominations([
            {"card": "a", "text": "Heading Body text over lines."},
            {"card": "a", "text": "Heading Body text over lines."},
        ])
        found = caption_correspondence(self.page, denom)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["duplicate"], 1)

    def test_nested_card_text_counts_toward_ancestors(self):
        page = write(self.root, "nested.html",
                     '<div data-card="outer">Before '
                     '<span data-card="inner">middle</span> after</div>')
        denom = self.denominations([
            {"card": "outer", "text": "Before middle after"},
            {"card": "inner", "text": "middle"},
        ])
        found = caption_correspondence(page, denom)
        self.assertEqual(found.status, "PASS")

    def test_directory_artefact_reads_every_html_file(self):
        write(self.root, "site/one.html",
              '<p data-card="x">First</p>')
        write(self.root, "site/two.html",
              '<p data-card="y">Second</p>')
        denom = self.denominations([
            {"card": "x", "text": "First"}, {"card": "y", "text": "Second"}])
        found = caption_correspondence(self.root / "site", denom)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["presented"], 2)

    def test_card_attr_override(self):
        page = write(self.root, "custom.html",
                     '<article data-beat="n1">Named otherwise</article>')
        denom = self.denominations([{"card": "n1", "text": "Named otherwise"}])
        found = caption_correspondence(page, denom, card_attr="data-beat")
        self.assertEqual(found.status, "PASS")

    def test_no_cards_is_info_never_a_vacuous_pass(self):
        page = write(self.root, "bare.html", "<html><body>No cards</body></html>")
        denom = self.denominations([])
        found = caption_correspondence(page, denom)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["cards"], 0)

    def test_unreadable_inputs_refuse_in_plain_words(self):
        denom = self.denominations([{"card": "a", "text": "x"}])
        missing = caption_correspondence(self.root / "nope.html", denom)
        self.assertEqual(missing.status, "FAIL")
        self.assertEqual(missing.fields["error"], "artefact-unreadable")
        bad = write(self.root, "bad.json", '{"card": "a"}')
        refused = caption_correspondence(self.page, bad)
        self.assertEqual(refused.status, "FAIL")
        self.assertEqual(refused.fields["error"], "denominations-unreadable")


class DispatchTests(unittest.TestCase):
    """The command dispatches through the CLI: the same surface
    the shell and the build pipeline see."""

    def run_cli(self, argv):
        with tempfile.TemporaryDirectory() as log_root:
            stream = io.StringIO()
            code = cli.main(argv, stream=stream, log_root=Path(log_root))
        return code, stream.getvalue().splitlines()

    def test_caption_correspondence_dispatches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = write(root, "page.html", PAGE)
            denom = write(root, "denom.json", json.dumps([
                {"card": "a", "text": "Heading Body text over lines."},
                {"card": "b", "text": "Inline bold word."},
                {"card": "c", "text": ""},
            ]))
            code, lines = self.run_cli(
                ["prove", "caption-correspondence", "--artefact", str(page),
                 "--denominations", str(denom)])
            self.assertEqual(code, 0)
            self.assertTrue(lines[-1].startswith("RESULT PASS"))
            failing = write(root, "fail.json", json.dumps(
                [{"card": "c", "text": "The caption that should stand here"}]))
            code, lines = self.run_cli(
                ["prove", "caption-correspondence", "--artefact", str(page),
                 "--denominations", str(failing), "--population"])
            self.assertEqual(code, 1)
            self.assertTrue(lines[-1].startswith("RESULT FAIL"))
            self.assertIn("blank=1", lines[-1])


if __name__ == "__main__":
    unittest.main()
