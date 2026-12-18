"""The expectation checks (issue #1044), ``sweep
read-back`` and ``sweep stale``: the pure core's literal
comparisons, the fetch seam's named failures, and the
handlers driven over tempdir surfaces — an exact
read-back, differing lines named with both readings, a
retired term standing on two surfaces, the empty-input
refusals, and an unfetchable surface named while the
rest complete. No test touches the network: the URL
fetch is driven through the opener seam with a fake.
"""
import io
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import sweepcheck, sweepverify


class TermsTests(unittest.TestCase):
    def test_lines_are_verbatim_terms(self):
        terms, problem = sweepcheck.parse_terms(
            "GameRight 0.2\nold product name\n")
        self.assertEqual(problem, "")
        self.assertEqual(terms, ["GameRight 0.2", "old product name"])

    def test_blank_lines_declare_nothing_and_a_duplicate_is_one(self):
        terms, _ = sweepcheck.parse_terms("\n  \nfoo\nfoo\nbar\n")
        self.assertEqual(terms, ["foo", "bar"])

    def test_a_list_naming_no_terms_is_a_problem(self):
        terms, problem = sweepcheck.parse_terms("\n \n")
        self.assertEqual(terms, [])
        self.assertIn("no terms", problem)


class DiffTests(unittest.TestCase):
    def test_identical_texts_have_no_differences(self):
        self.assertEqual(sweepcheck.diff_lines("a\nb\n", "a\nb\n"), [])

    def test_a_trailing_newline_is_not_an_extra_line(self):
        self.assertEqual(sweepcheck.diff_lines("a\nb", "a\nb\n"), [])

    def test_a_changed_line_reports_both_readings(self):
        diffs = sweepcheck.diff_lines("a\nold\nc\n", "a\nnew\nc\n")
        self.assertEqual(len(diffs), 1)
        self.assertEqual(diffs[0].kind, "differs")
        self.assertEqual((diffs[0].intended_no, diffs[0].published_no), (2, 2))
        self.assertEqual((diffs[0].intended, diffs[0].published), ("old", "new"))

    def test_missing_and_added_lines_are_named(self):
        diffs = sweepcheck.diff_lines("a\ngone\nc\n", "a\nc\nextra\n")
        kinds = [(d.kind, d.intended_no, d.published_no) for d in diffs]
        self.assertEqual(kinds, [("missing", 2, None), ("added", None, 3)])

    def test_an_empty_published_text_reports_every_line_missing(self):
        diffs = sweepcheck.diff_lines("a\nb\n", "")
        self.assertEqual([d.kind for d in diffs], ["missing", "missing"])


class StaleScanTests(unittest.TestCase):
    def test_every_standing_occurrence_is_reported(self):
        hits = sweepcheck.find_stale(
            "the old name stands\na clean line\nold name again, old name\n",
            ["old name"])
        self.assertEqual([(h.line_no, h.term) for h in hits],
                         [(1, "old name"), (3, "old name")])

    def test_matching_is_literal_and_case_sensitive(self):
        self.assertEqual(
            sweepcheck.find_stale("Old Name\n", ["old name"]), [])


class FetchTests(unittest.TestCase):
    def test_a_local_file_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "page.md"
            path.write_text("hello\n", encoding="utf-8")
            fetched = sweepcheck.fetch_surface(str(path))
        self.assertIsNone(fetched.problem)
        self.assertEqual(fetched.text, "hello\n")

    def test_a_missing_file_is_a_named_problem(self):
        fetched = sweepcheck.fetch_surface("/no/such/surface.md")
        self.assertIsNone(fetched.text)
        self.assertIn("cannot be read", fetched.problem)

    def test_a_url_reads_through_the_opener(self):
        fetched = sweepcheck.fetch_surface(
            "https://example.invalid/page",
            opener=lambda req, timeout=None: io.BytesIO(b"page\n"))
        self.assertIsNone(fetched.problem)
        self.assertEqual(fetched.text, "page\n")

    def test_a_failed_url_fetch_is_a_named_problem(self):
        def boom(req, timeout=None):
            raise urllib.error.URLError("no route")

        fetched = sweepcheck.fetch_surface(
            "https://example.invalid/page", opener=boom)
        self.assertIsNone(fetched.text)
        self.assertIn("fetch failed", fetched.problem)


class _Out:
    def __init__(self):
        self.lines = []

    def line(self, text=""):
        self.lines.append(text)


def run(handler, **args):
    ctx = SimpleNamespace(args=SimpleNamespace(**args), out=_Out())
    return handler(ctx), ctx


class HandlerFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return str(path)


class ReadBackHandlerTests(HandlerFixture):
    def test_an_exact_read_back_passes(self):
        intended = self.write("intended.md", "one\ntwo\n")
        surface = self.write("surface.md", "one\ntwo\n")
        (status, fields), ctx = run(
            sweepverify.read_back, surface=surface, intended=intended)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["mismatches"], 0)
        self.assertIn("stands exactly as intended", ctx.out.lines[-1])

    def test_differing_lines_fail_and_are_named(self):
        intended = self.write("intended.md", "one\nold\nthree\n")
        surface = self.write("surface.md", "one\nnew\nthree\nextra\n")
        (status, fields), ctx = run(
            sweepverify.read_back, surface=surface, intended=intended)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["mismatches"], 2)
        joined = "\n".join(ctx.out.lines)
        self.assertIn("intended:  old", joined)
        self.assertIn("published: new", joined)
        self.assertIn("no intended line behind it: extra", joined)

    def test_an_empty_intended_text_refuses(self):
        intended = self.write("intended.md", "")
        surface = self.write("surface.md", "one\n")
        (status, fields), _ = run(
            sweepverify.read_back, surface=surface, intended=intended)
        self.assertEqual((status, fields["error"]),
                         ("FAIL", "empty-intended"))

    def test_an_unreadable_intended_text_refuses(self):
        surface = self.write("surface.md", "one\n")
        (status, fields), _ = run(
            sweepverify.read_back, surface=surface,
            intended=str(self.root / "nope.md"))
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-intended"))

    def test_an_unfetchable_surface_is_named_and_fails(self):
        intended = self.write("intended.md", "one\n")
        missing = str(self.root / "gone.md")
        (status, fields), ctx = run(
            sweepverify.read_back, surface=missing, intended=intended)
        self.assertEqual((status, fields["error"]),
                         ("FAIL", "surface-unfetchable"))
        self.assertIn(missing, ctx.out.lines[0])
        self.assertIn("stands unverified", ctx.out.lines[0])


class StaleHandlerTests(HandlerFixture):
    def test_a_term_standing_on_two_surfaces_reports_both(self):
        terms = self.write("terms.txt", "old name\n")
        one = self.write("one.md", "the old name stands\n")
        two = self.write("two.md", "clean\nold name here\n")
        (status, fields), ctx = run(
            sweepverify.stale, terms=terms, surface=[one, two])
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["occurrences"], 2)
        joined = "\n".join(ctx.out.lines)
        self.assertIn(f"{one} line 1 [old name]", joined)
        self.assertIn(f"{two} line 2 [old name]", joined)

    def test_a_clean_set_passes(self):
        terms = self.write("terms.txt", "old name\n")
        one = self.write("one.md", "all new\n")
        (status, fields), _ = run(
            sweepverify.stale, terms=terms, surface=[one])
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["occurrences"], 0)

    def test_an_empty_terms_list_refuses_before_any_fetch(self):
        terms = self.write("terms.txt", "\n")
        (status, fields), _ = run(
            sweepverify.stale, terms=terms,
            surface=[str(self.root / "gone.md")])
        self.assertEqual((status, fields["error"]), ("FAIL", "empty-terms"))

    def test_no_surface_named_refuses(self):
        terms = self.write("terms.txt", "old name\n")
        (status, fields), _ = run(
            sweepverify.stale, terms=terms, surface=None)
        self.assertEqual((status, fields["error"]), ("FAIL", "no-surface"))

    def test_an_unfetchable_surface_is_named_and_the_rest_complete(self):
        terms = self.write("terms.txt", "old name\n")
        good = self.write("good.md", "old name stands\n")
        missing = str(self.root / "gone.md")
        (status, fields), ctx = run(
            sweepverify.stale, terms=terms, surface=[missing, good])
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["unchecked"], 1)
        self.assertEqual(fields["occurrences"], 1)
        joined = "\n".join(ctx.out.lines)
        self.assertIn("stands unchecked", joined)
        self.assertIn(f"{good} line 1 [old name]", joined)


class CliDispatchTests(HandlerFixture):
    """Both commands driven through the CLI's own dispatch:
    the registry carries them, the parser takes their
    arguments, and the contract's RESULT line closes."""

    def dispatch(self, argv):
        from gameright.core import cli

        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=self.root)
        return code, stream.getvalue()

    def test_read_back_dispatch_passes_on_an_exact_surface(self):
        intended = self.write("intended.md", "one\ntwo\n")
        surface = self.write("surface.md", "one\ntwo\n")
        code, out = self.dispatch(
            ["sweep", "read-back", "--surface", surface,
             "--intended", intended])
        self.assertEqual(code, 0)
        self.assertIn("RESULT PASS", out)

    def test_stale_dispatch_fails_on_a_standing_term(self):
        terms = self.write("terms.txt", "old name\n")
        surface = self.write("surface.md", "the old name stands\n")
        code, out = self.dispatch(
            ["sweep", "stale", "--terms", terms,
             "--surface", surface])
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", out)
        self.assertIn("[old name]", out)


if __name__ == "__main__":
    unittest.main()
