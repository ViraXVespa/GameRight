"""Viewer lines (issue #951): the authored field's discipline,
the extraction rule and its order, the clause cut, and the
provenance that never upgrades.

The suite in unittest form — CI's suites run unittest discovery
in a plain interpreter, the house's standing form.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.lines import derive_line, extract_line, served_fields  # noqa: E402


def event(summary="", line="", type="issue.updated"):
    return make_event(
        type,
        occurred_at=1000.0,
        observed_at=1000.5,
        provenance="reported",
        source_key=f"test:{type}:{summary[:12]}:{line[:12]}",
        source_record={},
        summary=summary,
        line=line,
    )


class AuthoredLineTests(unittest.TestCase):
    def test_authored_line_is_stored_verbatim_with_its_provenance(self):
        ev = event(line="Fixing the download page so players can get the game again")
        self.assertEqual(
            derive_line(ev),
            ("Fixing the download page so players can get the game again", "authored"),
        )
        self.assertEqual(
            served_fields(ev),
            {"line": "Fixing the download page so players can get the game again",
             "line_source": "authored"},
        )

    def test_provenance_never_upgrades(self):
        # An extractable summary stands beside the authored line;
        # the item still carries the author's words, marked authored.
        ev = event(
            summary="## A heading the extraction would happily take",
            line="The worker's own words for what it is doing",
        )
        self.assertEqual(
            derive_line(ev),
            ("The worker's own words for what it is doing", "authored"),
        )

    def test_no_line_and_no_source_text_carries_no_fields(self):
        ev = event(summary="")
        self.assertIsNone(derive_line(ev))
        self.assertEqual(served_fields(ev), {})


class ExtractionOrderTests(unittest.TestCase):
    def test_heading_beats_bold_lead_and_first_sentence(self):
        text = ("Some opening sentence that would otherwise lead. "
                "**A bold lead stands here too.**\n"
                "## The heading the source leads with\nBody follows.")
        self.assertEqual(extract_line(text), "The heading the source leads with")

    def test_bold_lead_beats_first_sentence(self):
        text = "**The fix is in and the page reads clean.** A longer sentence follows it here."
        self.assertEqual(extract_line(text), "The fix is in and the page reads clean")

    def test_first_sentence_is_the_fallback(self):
        text = "The download page works again for every visitor. The rest of the note goes on."
        self.assertEqual(extract_line(text), "The download page works again for every visitor")

    def test_trailing_date_parenthetical_is_dropped(self):
        text = "## The viewer count is live on the page (Vira, 2026-12-17 12:36 CST)"
        self.assertEqual(extract_line(text), "The viewer count is live on the page")

    def test_a_parenthetical_without_a_year_is_kept(self):
        text = "## The build stands (all suites green)"
        self.assertEqual(extract_line(text), "The build stands (all suites green)")

    def test_short_source_passes_as_written(self):
        self.assertEqual(extract_line("Short and already plain."), "Short and already plain")


class ClauseCutTests(unittest.TestCase):
    def test_cut_lands_on_an_em_dash(self):
        text = ("## The viewer count — one two three four five six seven "
                "eight nine ten eleven twelve thirteen, and more words "
                "follow after this comma here today")
        line = extract_line(text)
        self.assertEqual(line, "The viewer count")
        self.assertLessEqual(len(line.split()), 15)

    def test_cut_lands_on_a_comma(self):
        text = ("The first part of this sentence is short, and the rest of it "
                "keeps going well past the fifteen word limit for a viewer line")
        self.assertEqual(extract_line(text), "The first part of this sentence is short")

    def test_cut_lands_on_a_semicolon(self):
        text = ("Windows builds pass on the laptop now; the remaining failures "
                "are all in the older test forms still waiting for their cure")
        self.assertEqual(extract_line(text), "Windows builds pass on the laptop now")

    def test_cut_lands_on_a_colon(self):
        text = ("One thing is certain: the rest of this sentence runs far beyond "
                "the fifteen words a viewer line is allowed to carry here")
        self.assertEqual(extract_line(text), "One thing is certain")

    def test_the_longest_fitting_boundary_wins(self):
        text = ("Alpha beta gamma, delta epsilon zeta, eta theta iota kappa lambda, "
                "mu nu xi omicron pi rho sigma tau upsilon phi chi")
        self.assertEqual(
            extract_line(text),
            "Alpha beta gamma, delta epsilon zeta, eta theta iota kappa lambda",
        )

    def test_a_fragment_cut_yields_no_line(self):
        # The only boundary inside the limit leaves a one-word
        # fragment ("Running" off a long relayed summary): a stub
        # is not a line, so the source yields none.
        text = ("Running: some extremely long unbroken command line that "
                "never offers another clause boundary to cut cleanly at")
        self.assertIsNone(extract_line(text))

    def test_first_clause_over_the_limit_yields_no_line(self):
        # The measured 16-of-300 shape: the first clause alone runs
        # past fifteen words, so there is no clean cut — no line,
        # never a hard word cap with an invented ending.
        text = ("This opening clause simply keeps going and going with more and "
                "more words added on top, before any boundary ever arrives here")
        self.assertIsNone(extract_line(text))

    def test_no_boundary_inside_the_limit_yields_no_line(self):
        text = ("Word after word after word after word after word after word "
                "after word after word after word after word.")
        self.assertIsNone(extract_line(text))

    def test_empty_and_blank_sources_yield_no_line(self):
        self.assertIsNone(extract_line(""))
        self.assertIsNone(extract_line("   \n  "))


class ReaderShapedEventTests(unittest.TestCase):
    """Reader-derived workers author nothing: their relayed events
    carry a tool description or a lifecycle label for a summary,
    neither of which denominates a source text — so their items
    take no extracted line from the relay, ever. A line reaches
    their items only from a denominated source on the item (its
    opening title) or from an authored line. Nothing wakes to
    write one for them."""

    def test_relayed_tool_description_is_no_source_text(self):
        ev = event(
            type="worker.activity",
            summary="Completed: the full core suite on the laptop, all green",
        )
        self.assertIsNone(derive_line(ev))

    def test_relayed_command_text_is_no_source_text(self):
        ev = event(
            type="worker.activity",
            summary="Completed: `gh run watch 50124225137 --repo ViraXVespa/GameRight`",
        )
        self.assertIsNone(derive_line(ev))

    def test_lifecycle_label_is_no_source_text(self):
        ev = event(
            type="worker.started",
            summary="Worker w-1 started (GameRight#951)",
        )
        self.assertIsNone(derive_line(ev))


class SourceTextTests(unittest.TestCase):
    """Which summaries denominate a source text (the correction
    on #951): the source's own words ride in a summary only as a
    heading, a bold lead, or a human-written title in the
    adapters' denominated tail forms. Manufactured labels —
    however short — denominate nothing."""

    def test_issue_opened_title_is_a_source(self):
        ev = event(summary="ViraXVespa/GameRight#951 opened: The board needs a voice viewers can follow")
        self.assertEqual(
            derive_line(ev),
            ("The board needs a voice viewers can follow", "extracted"),
        )

    def test_pr_merged_title_is_a_source(self):
        ev = event(summary="ViraXVespa/GameRight#1028 PR merged: Viewer lines for the signaling board")
        self.assertEqual(
            derive_line(ev),
            ("Viewer lines for the signaling board", "extracted"),
        )

    def test_gpu_job_title_is_a_source(self):
        ev = event(summary="GPU job finished: Smoke pass over the new character sheet")
        self.assertEqual(
            derive_line(ev),
            ("Smoke pass over the new character sheet", "extracted"),
        )

    def test_the_headed_em_dash_title_is_a_source(self):
        ev = event(summary="Issue #952 claimed — The journal, the feed, and the page")
        self.assertEqual(
            derive_line(ev),
            ("The journal, the feed, and the page", "extracted"),
        )

    def test_a_long_title_cuts_at_its_clause_boundary(self):
        ev = event(
            summary=("ViraXVespa/DepthDriver#2370 PR opened: The red, named before "
                     "its cure pushes: changelog and the changelog-entry forms "
                     "both failed on the first head tonight")
        )
        self.assertEqual(
            derive_line(ev),
            ("The red, named before its cure pushes", "extracted"),
        )

    def test_comment_labels_denominate_nothing(self):
        for summary in (
            "ViraXVespa/GameRight#951: comment by ViraXVespa",
            "ViraXVespa/GameRight#951: principal commented",
            "ViraXVespa/GameRight#951: claim taken",
            "ViraXVespa/GameRight#951: claim released",
            "ViraXVespa/GameRight#951: gate label blocked added",
        ):
            self.assertIsNone(derive_line(event(summary=summary)), summary)

    def test_machine_labels_denominate_nothing(self):
        for summary in (
            "ViraXVespa/GameRight#1028 PR updated (head 8703d4e)",
            "ViraXVespa/GameRight#1028 CI success (rollup 21 checks on 8703d4e)",
            "GPU tenant idle: no job running, none queued",
            "GPU tenant busy only with verification while productive work waits",
        ):
            self.assertIsNone(derive_line(event(summary=summary)), summary)


if __name__ == "__main__":
    unittest.main()
