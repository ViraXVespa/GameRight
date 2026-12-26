from __future__ import annotations
from lineskit import *  # noqa: F401,F403
import unittest
from gameright.signal.lines import derive_line, extract_line, served_fields  # noqa: E402
from lineskit import event


class SourceTextTests(unittest.TestCase):
    """Which summaries state a source text (the correction
    on #951): the source's own words ride in a summary only as a
    heading, a bold lead, or a human-written title in the
    adapters' stated tail forms. Manufactured labels —
    however short — state nothing."""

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

    def test_comment_labels_name_nothing(self):
        for summary in (
            "ViraXVespa/GameRight#951: comment by ViraXVespa",
            "ViraXVespa/GameRight#951: principal commented",
            "ViraXVespa/GameRight#951: claim taken",
            "ViraXVespa/GameRight#951: claim released",
            "ViraXVespa/GameRight#951: gate label blocked added",
        ):
            self.assertIsNone(derive_line(event(summary=summary)), summary)

    def test_machine_labels_name_nothing(self):
        for summary in (
            "ViraXVespa/GameRight#1028 PR updated (head 8703d4e)",
            "ViraXVespa/GameRight#1028 CI success (rollup 21 checks on 8703d4e)",
            "GPU tenant idle: no job running, none queued",
            "GPU tenant busy only with verification while productive work waits",
        ):
            self.assertIsNone(derive_line(event(summary=summary)), summary)


if __name__ == "__main__":
    unittest.main()
