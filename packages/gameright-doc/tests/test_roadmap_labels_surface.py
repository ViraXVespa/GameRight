from labelskit import *  # noqa: F401,F403
import unittest
from unittest import mock
from gameright.core import found as found_mod
from gameright.doc.roadmap import board_read as board_read_mod
from roadmapkit import FakeGh, TreeCase, gh_issue
from labelskit import LABELS_SOURCE, M1, SweepGh, labels_gh, labels_gh_plain


class LabelSurfaceTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", LABELS_SOURCE)

    def run_action(self, action, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap(action, **opts)

    def test_list_names_triage_states_and_counts_stay_on_the_board(self):
        found = self.run_action("list", labels_gh())
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        # The counts stand on progress alone: only done-piece is
        # done, however the labels describe the rest.
        self.assertIn("M1 — Core: 1 of 7 done", text)
        self.assertIn("open: gated-piece — Gated piece (gated) — #21", text)
        self.assertIn(
            "open: flying-piece — Flying piece (in-progress) — #22, 23", text
        )
        self.assertIn(
            "open: standing-piece — Standing piece (standing) — #26", text
        )
        self.assertIn(
            "open: buildable-piece — Buildable piece (buildable) — #27", text
        )
        self.assertNotIn("open: done-piece", text)

    def test_show_names_labels_gate_and_dispute(self):
        gh = labels_gh()
        shown = self.run_action("show", gh, id="gated-piece")
        text = "\n".join(shown.lines)
        self.assertIn("status: gated", text)
        self.assertIn("desk: hq", text)
        self.assertIn("state: gated", text)
        self.assertIn("gate: gpu", text)
        shown = self.run_action("show", gh, id="disputed-piece")
        text = "\n".join(shown.lines)
        self.assertIn(
            "desk: disputed — cited issues disagree (hq, pool)", text
        )
        self.assertIn("status: planned", text)

    def test_show_names_resource_markers_apart_from_the_needs_field(self):
        # flying-piece's item carries no `needs:` field; the
        # marker comes from issue #22's needs: LABEL — and the
        # line says so, because the two share a word.
        shown = self.run_action("show", labels_gh(), id="flying-piece")
        text = "\n".join(shown.lines)
        self.assertIn("resources: needs:gpu", text)
        self.assertIn("the cited issues' `needs:` labels", text)
        shown = self.run_action("show", labels_gh(), id="gated-piece")
        self.assertNotIn("resources:", "\n".join(shown.lines))

    def test_derivation_note_names_disputed_items(self):
        found = self.run_action("list", labels_gh())
        text = "\n".join(found.lines)
        self.assertIn(
            "1 item(s) carry disputed label families (disputed-piece)",
            text,
        )

    def test_triage_by_state_orders_the_work(self):
        found = self.run_action("list", labels_gh(), triage="state")
        text = "\n".join(found.lines)
        headers = [
            ln for ln in found.lines if ln.startswith("state: ")
        ]
        self.assertEqual(
            headers,
            [
                "state: gated (2)",
                "state: buildable (1)",
                "state: in-progress (1) — GPU-serial "
                "(a member carries needs:gpu)",
                "state: standing (1)",
                "state: planned (1)",
                "state: done (1)",
            ],
        )
        self.assertIn(
            "gated-piece — Gated piece (gated) — #21 — gate: gpu", text
        )
        self.assertIn("gate: (unnamed)", text)
        # The marker rides the item line too: flying-piece's
        # partial needs:gpu marking (one of two issues) is
        # enough — the union rule.
        self.assertIn(
            "flying-piece — Flying piece (in-progress) — #22, 23"
            " — needs:gpu",
            text,
        )

    def test_triage_by_desk(self):
        found = self.run_action("list", labels_gh(), triage="desk")
        text = "\n".join(found.lines)
        self.assertIn("desk: hq (1)", text)
        self.assertIn("desk: pool (1)", text)
        self.assertIn("desk: (none) (4)", text)
        self.assertIn("disputed desk (1)", text)
        self.assertIn("cited issues disagree: hq, pool", text)

    def test_offline_degradation_names_labels_unmeasured(self):
        gh = FakeGh(fail_lists=True)
        found = self.run_action("list", gh, triage="desk")
        text = "\n".join(found.lines)
        # No board, no labels: every cited item falls under
        # (none) and the derivation note names the output
        # source-state, UNMEASURED — the label layer degrades
        # under exactly the state derivation's contract.
        self.assertIn("desk: (none) (7)", text)
        self.assertIn("UNMEASURED", text)
        shown = self.run_action("show", gh, id="gated-piece")
        self.assertNotIn("desk:", "\n".join(shown.lines))


class LabelDriftReadTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", LABELS_SOURCE)

    def test_label_drift_lines(self):
        sweep = [
            gh_issue(77, "OPEN", ["state:buildable"], "Orphan"),
            gh_issue(78, "OPEN", ["lane:voice"], "Retired axis"),
        ]
        found = self.run_issues(labels_gh(sweep=sweep))
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn(
            "item disputed-piece's cited issues disagree on desk: — "
            "#24 carries desk:hq and #25 carries desk:pool",
            text,
        )
        self.assertIn(
            "issue #23 carries no state: label, but item "
            "flying-piece's other cited issues carry state:in-flight",
            text,
        )
        self.assertIn(
            "item done-piece derives done from its cited issues, "
            "but they carry state:gated — the state label outlived "
            "the work",
            text,
        )
        self.assertIn(
            "item gateless-piece is gated — its cited issues carry "
            "state:gated — but the item names no gate",
            text,
        )
        self.assertIn(
            "issue #77 (Orphan) carries state:buildable but no "
            "roadmap item claims it",
            text,
        )
        # lane: is retired as an axis: the sweep does not report
        # it, even on an unclaimed issue carrying nothing else.
        self.assertNotIn("#78", text)

    def test_sweep_gap_is_named_not_silent(self):
        # The plain FakeGh cannot answer the unfiltered sweep;
        # the report must say its coverage is partial.
        found = self.run_issues(labels_gh_plain())
        text = "\n".join(found.lines)
        self.assertIn("the taxonomy sweep could not be read", text)

    def test_clean_label_board_passes(self):
        clean = """\
milestones:
  M1: Core

items:
  - id: tidy-piece
    title: Tidy piece
    milestone: M1
    issue: 31
    status: planned
"""
        self.write("design/roadmap.yaml", clean)
        gh = SweepGh(
            labelled={
                M1: [
                    gh_issue(
                        31, "OPEN",
                        [M1, "desk:hq", "state:buildable"], "Tidy",
                    )
                ]
            },
            sweep=[],
        )
        found = self.run_issues(gh)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertNotIn("taxonomy sweep", "\n".join(found.lines))


if __name__ == "__main__":
    unittest.main()
