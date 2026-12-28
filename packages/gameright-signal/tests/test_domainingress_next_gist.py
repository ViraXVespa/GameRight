from __future__ import annotations
from domainingresskit import *  # noqa: F401,F403
import re
import unittest
from gameright.signal import domainingress  # noqa: E402


# Two specimens from the experiment's test set (GR
# #2422): her own messages, verbatim from the record,
# standing here as the gist's regression ground.
MERGE_HELL = (
    "We should make eliminating merge hell the new priority "
    "(not an emergency, just what I want focused on), then focus "
    "on the tooling side the signal stuff and CI optimizations "
    "simultaneously after merge hell is finally gone.")
FACEPALM_LINE = (
    "Now instead of a 🤦 when you fuck up you get a 🎉 when "
    "you do something good.")


def _word_pool(text):
    return re.findall(r"[a-z0-9']+", text.lower())


class ClauseGistTests(unittest.TestCase):
    """The extractive clause condenser, no server: the
    route's standing gist — the cap held, one line,
    every word the input's own, the same line every
    time."""

    def test_a_message_within_the_cap_stands_whole(self):
        self.assertEqual(
            domainingress.clause_gist("One short line."),
            "One short line.")

    def test_the_gist_holds_the_cap_on_a_long_message(self):
        out = domainingress.clause_gist(MERGE_HELL)
        self.assertLessEqual(
            len(out.split()), domainingress.GIST_WORD_CAP)
        self.assertNotIn("\n", out)

    def test_the_gist_invents_nothing(self):
        # An extract cannot fabricate: every word of
        # the line stands in the input's words, counted
        # with multiplicity — the experiment's own
        # mechanical check, standing here as a test.
        for text in (MERGE_HELL, FACEPALM_LINE):
            pool = _word_pool(text)
            for word in _word_pool(domainingress.clause_gist(text)):
                self.assertIn(word, pool)
                pool.remove(word)

    def test_the_gist_is_deterministic(self):
        self.assertEqual(
            domainingress.clause_gist(MERGE_HELL),
            domainingress.clause_gist(MERGE_HELL))

    def test_the_facepalm_specimen_condenses_under_the_cap(self):
        out = domainingress.clause_gist(FACEPALM_LINE)
        self.assertLessEqual(
            len(out.split()), domainingress.GIST_WORD_CAP)
        self.assertNotEqual(out, FACEPALM_LINE)


class GistLineTests(unittest.TestCase):
    """The line form stands over every condenser: the
    route's cap and one line, whoever condensed."""

    def test_the_cap_stands_over_a_named_condenser(self):
        over = lambda text: " ".join(f"word{n}" for n in range(30))  # noqa: E731
        out = domainingress.gist_line("anything", over)
        self.assertEqual(
            len(out.split()), domainingress.GIST_WORD_CAP)

    def test_one_line_stands_over_a_named_condenser(self):
        out = domainingress.gist_line(
            "anything", lambda text: "first line\nsecond line")
        self.assertNotIn("\n", out)

    def test_the_standing_condenser_is_the_clause_route(self):
        self.assertEqual(
            domainingress.gist_line(MERGE_HELL),
            domainingress.clause_gist(MERGE_HELL))


class ModelGistTests(unittest.TestCase):
    """The model condenser, its loader faked: the call
    shape stands — the fixed prompt formed whole, the
    load lazy and once, a failed load loud and naming
    its model. The real model's run stands as the
    slice's live specimen on GR #2422's record, in the
    experiment's environment; no model stack stands
    in this suite."""

    def test_the_prompt_is_the_fixed_prompt_formed_whole(self):
        seen = []

        def loader(ref):
            return lambda prompt: seen.append(prompt) or "a gist line"

        gist = domainingress.ModelGist("some/model", loader=loader)
        self.assertEqual(gist("her message"), "a gist line")
        self.assertEqual(
            seen, [domainingress.GIST_PROMPT.format(text="her message")])

    def test_the_load_is_lazy_and_stands_once(self):
        calls = []

        def loader(ref):
            calls.append(ref)
            return lambda prompt: "a gist line"

        gist = domainingress.ModelGist("some/model", loader=loader)
        self.assertEqual(calls, [])
        gist("one")
        gist("two")
        self.assertEqual(calls, ["some/model"])

    def test_a_failed_load_is_loud_and_names_the_model(self):
        def loader(ref):
            raise OSError("no such directory")

        gist = domainingress.ModelGist("gone/model", loader=loader)
        with self.assertRaises(RuntimeError) as caught:
            gist("her message")
        self.assertIn("gone/model", str(caught.exception))


class ProcessGistTests(unittest.TestCase):
    """The processing with the gist named: the flag
    check reads the input whatever the condenser
    does — the experiment's model specimen (a gist
    that strips both emoji) lands its flag here."""

    def test_a_gist_that_drops_the_marker_cannot_unland_the_flag(self):
        out = domainingress.process_text(
            "the run crashed again 🤦",
            gist=lambda text: "the run crashed again")
        self.assertEqual(out.body, "the run crashed again")
        self.assertEqual(out.flags, ("facepalm",))

    def test_the_default_processing_holds_the_gist_cap(self):
        out = domainingress.process_text(MERGE_HELL)
        self.assertLessEqual(
            len(out.body.split()), domainingress.GIST_WORD_CAP)


if __name__ == "__main__":
    unittest.main()
