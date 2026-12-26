from __future__ import annotations
from domainingresskit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.signal import domainingress, domainschema  # noqa: E402
from domainingresskit import SECRET


class IngressShapeTests(unittest.TestCase):
    """The route's denomination, no server: the check's
    table stands inside the schema's closed flags set,
    the screen and the condensation behave as the module
    states, and the display read's SQL names one table."""

    def test_ambiguous_cases_stand_inside_the_closed_set(self):
        for _marker, flag in domainingress.AMBIGUOUS_CASES:
            self.assertIn(flag, domainschema.FIGURE_FLAGS)

    def test_facepalm_is_the_first_case(self):
        self.assertEqual(
            domainingress.AMBIGUOUS_CASES[0], ("🤦", "facepalm"))

    def test_screen_names_the_class_and_carries_no_value(self):
        text, hit = domainingress.screen(
            f"the deploy token is {SECRET} and it works")
        self.assertEqual(hit, ("token-shape",))
        self.assertNotIn(SECRET, text)
        self.assertIn("[screened: token-shape]", text)

    def test_screen_credential_assignment(self):
        text, hit = domainingress.screen("note: password = hunter2 ok")
        self.assertIn("credential-assignment", hit)
        self.assertNotIn("hunter2", text)

    def test_screen_clean_text_passes_whole(self):
        text, hit = domainingress.screen("the dungeon run went well")
        self.assertEqual((text, hit), ("the dungeon run went well", ()))

    def test_condense_keeps_short_text_whole(self):
        self.assertEqual(
            domainingress.condense("One short line."), "One short line.")

    def test_condense_holds_the_budget(self):
        long = " ".join(
            f"Sentence number {n} stands here." for n in range(30))
        out = domainingress.condense(long)
        self.assertLessEqual(
            len(out.split()), domainingress.CONDENSED_WORD_BUDGET)
        self.assertTrue(out.startswith("Sentence number 0"))

    def test_condense_is_deterministic(self):
        long = " ".join(f"Word{n} follows." for n in range(40))
        self.assertEqual(
            domainingress.condense(long), domainingress.condense(long))

    def test_process_lands_the_flag_from_the_output(self):
        out = domainingress.process_text("the run crashed again 🤦")
        self.assertEqual(out.flags, ("facepalm",))
        self.assertIn("🤦", out.body)

    def test_process_no_flag_when_the_marker_is_trimmed(self):
        # The check runs on the processed output: a 🤦 in a
        # sentence the condensation drops lands no flag.
        raw = " ".join(
            f"Filler sentence {n} stands here." for n in range(20))
        raw += " The crash was something else entirely 🤦"
        out = domainingress.process_text(raw)
        self.assertNotIn("🤦", out.body)
        self.assertEqual(out.flags, ())

    def test_process_screens_before_it_stores(self):
        out = domainingress.process_text(
            f"shipping with {SECRET} in the log 🤦")
        self.assertNotIn(SECRET, out.body)
        self.assertEqual(out.screened, ("token-shape",))
        self.assertEqual(out.flags, ("facepalm",))

    def test_display_read_names_one_table(self):
        source = (Path(domainingress.__file__).parent / "author.py").read_text(encoding="utf-8")
        display = source[source.index("def display_texts"):]
        self.assertIn("FROM sanitized_texts", display)
        for other in ("journal", "issues", "workers", "deliveries"):
            self.assertNotIn(other, display)
