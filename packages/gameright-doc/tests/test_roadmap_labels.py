"""Roadmap label-layer tests (#465): the taxonomy labels on a
cited item's issues — desk:/state: agreement families and the
needs: resource family — deriving the item's owner, triage
state and resource markers, and the drift read's label
reports.

The area axis is not here: `lane:` retired under the adoption
ruling (2026-12-13) in favour of the derived row — those
tests live in test_roadmap_rows.py, and one test below pins
that lane: labels are simply not read any more.
"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import found as found_mod
from gameright.doc import roadmap as roadmap_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc import roadmap_labels

from roadmapkit import FakeGh, TreeCase, gh_issue


LABELS_SOURCE = """\
milestones:
  M1: Core

items:
  - id: gated-piece
    title: Gated piece
    milestone: M1
    issue: 21
    needs: gpu
    status: planned
  - id: gateless-piece
    title: Gateless piece
    milestone: M1
    issue: 29
    status: planned
  - id: flying-piece
    title: Flying piece
    milestone: M1
    issue: 22, 23
    status: planned
  - id: disputed-piece
    title: Disputed piece
    milestone: M1
    issue: 24, 25
    status: planned
  - id: standing-piece
    title: Standing piece
    milestone: M1
    issue: 26
    status: planned
  - id: buildable-piece
    title: Buildable piece
    milestone: M1
    issue: 27
    status: planned
  - id: done-piece
    title: Done piece
    milestone: M1
    issue: 28
    needs: gpu
    status: done
"""

M1 = "milestone:M1"


def labels_gh(sweep=None):
    """The board for LABELS_SOURCE. Every cited issue rides the
    milestone label read, so derivation sees states and labels
    in one universe. Issue #22 alone carries the needs:gpu
    resource label — flying-piece's marking is partial on
    purpose (a union does not care)."""
    board = [
        gh_issue(21, "OPEN", [M1, "desk:hq", "state:gated"], "Gated"),
        gh_issue(29, "OPEN", [M1, "state:gated"], "Gateless"),
        gh_issue(22, "OPEN", [M1, "state:in-flight", "needs:gpu"], "Fly A"),
        gh_issue(23, "CLOSED", [M1], "Fly B"),
        gh_issue(24, "OPEN", [M1, "desk:hq"], "Dispute A"),
        gh_issue(25, "OPEN", [M1, "desk:pool"], "Dispute B"),
        gh_issue(26, "OPEN", [M1, "state:standing", "desk:pool"], "Standing"),
        gh_issue(27, "OPEN", [M1, "state:buildable"], "Buildable"),
        gh_issue(28, "CLOSED", [M1, "state:gated"], "Done"),
    ]
    return SweepGh(labelled={M1: board}, sweep=sweep)


class SweepGh(FakeGh):
    """FakeGh that also answers the drift read's unfiltered
    taxonomy sweep (#465): a list call with no --label."""

    def __init__(self, *args, sweep=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.sweep = sweep

    def __call__(self, *args):
        if args[:2] == ("issue", "list") and "--label" not in args:
            self.calls.append(args)
            if self.fail_lists:
                return None
            return json.dumps(self.sweep or [])
        return super().__call__(*args)


class LabelUnitTests(unittest.TestCase):
    """The pure rules: agreement, dispute, missing, precedence,
    resource union."""

    def test_agreement_carries_the_value(self):
        labs = roadmap_labels.item_labels(
            [{"desk:hq", "state:gated"}, {"desk:hq"}], [1, 2], "planned", ""
        )
        self.assertEqual(labs.value("desk"), "hq")
        self.assertEqual(labs.value("state"), "gated")
        self.assertEqual(labs.disputed, {})

    def test_disagreement_carries_no_value(self):
        labs = roadmap_labels.item_labels(
            [{"desk:hq"}, {"desk:pool"}], [1, 2], "planned", ""
        )
        self.assertIsNone(labs.value("desk"))
        self.assertEqual(labs.disputed, {"desk": ("hq", "pool")})

    def test_missing_family_is_a_gap_not_a_block(self):
        labs = roadmap_labels.item_labels(
            [{"state:in-flight"}, set()], [1, 2], "in-progress", ""
        )
        self.assertEqual(labs.value("state"), "in-flight")
        self.assertEqual(labs.missing, {"state": (2,)})

    def test_lane_labels_are_not_read(self):
        # The adoption ruling retired lane: as an axis: it is in
        # no family declaration, so a board still carrying it
        # derives nothing from it.
        labs = roadmap_labels.item_labels(
            [{"lane:gpu"}, {"lane:cpu"}], [1, 2], "planned", ""
        )
        self.assertEqual(labs.values, {})
        self.assertEqual(labs.disputed, {})
        self.assertEqual(
            roadmap_labels.taxonomy_labels({"lane:gpu", "desk:hq"}),
            [("desk", "hq")],
        )

    def test_resources_union_without_dispute_or_missing(self):
        # needs: is a resource family, not an agreement family:
        # partial marking carries the marker, earns no dispute
        # and no missing report — if any part of the work needs
        # the GPU, the item's work queues on it.
        labs = roadmap_labels.item_labels(
            [{"needs:gpu"}, set()], [1, 2], "planned", ""
        )
        self.assertEqual(labs.resources, {"needs": ("gpu",)})
        self.assertEqual(labs.disputed, {})
        self.assertEqual(labs.missing, {})
        none = roadmap_labels.item_labels(
            [{"desk:hq"}, {"desk:hq"}], [1, 2], "planned", ""
        )
        self.assertEqual(none.resources, {})

    def test_precedence_done_outranks_every_label(self):
        self.assertEqual(
            roadmap_labels.triage_state("done", "gated"), "done"
        )
        self.assertEqual(
            roadmap_labels.triage_state("done", "buildable"), "done"
        )

    def test_precedence_gated_outranks_the_open_board(self):
        # All cited issues open: the board alone would say
        # planned; the gate label is the truer word.
        self.assertEqual(
            roadmap_labels.triage_state("planned", "gated"), "gated"
        )
        self.assertEqual(
            roadmap_labels.triage_state("in-progress", "gated"), "gated"
        )

    def test_precedence_standing_inflight_buildable(self):
        self.assertEqual(
            roadmap_labels.triage_state("planned", "standing"), "standing"
        )
        # in-flight with nothing closed yet still reads started.
        self.assertEqual(
            roadmap_labels.triage_state("planned", "in-flight"),
            "in-progress",
        )
        self.assertEqual(
            roadmap_labels.triage_state("in-progress", None), "in-progress"
        )
        self.assertEqual(
            roadmap_labels.triage_state("planned", "buildable"), "buildable"
        )
        self.assertEqual(
            roadmap_labels.triage_state("planned", None), "planned"
        )
        # An unknown state: value steers nothing.
        self.assertEqual(
            roadmap_labels.triage_state("planned", "someday"), "planned"
        )

    def test_a_new_family_joins_by_declaration_alone(self):
        # The steer on #465: the family set is declared in
        # exactly one place, so a new family joins by naming it
        # in FAMILIES. Patch the declaration and the whole
        # machinery (agreement, dispute, taxonomy listing)
        # handles the new family with no per-family code.
        with mock.patch.object(
            roadmap_labels.families, "FAMILIES",
            roadmap_labels.FAMILIES + ("door",),
        ):
            labs = roadmap_labels.item_labels(
                [{"door:media"}, {"door:media", "desk:hq"}],
                [1, 2], "planned", "",
            )
            self.assertEqual(labs.value("door"), "media")
            self.assertEqual(
                roadmap_labels.taxonomy_labels({"door:media", "desk:hq"}),
                [("desk", "hq"), ("door", "media")],
            )
            disputed = roadmap_labels.item_labels(
                [{"door:media"}, {"door:doc"}], [1, 2], "planned", ""
            )
            self.assertIsNone(disputed.value("door"))
            self.assertEqual(
                disputed.disputed, {"door": ("doc", "media")}
            )

    def test_gate_is_the_items_needs_field(self):
        labs = roadmap_labels.item_labels(
            [{"state:gated"}], [1], "planned", "gpu"
        )
        self.assertEqual(labs.triage_state, "gated")
        self.assertEqual(labs.gate, "gpu")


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


def labels_gh_plain():
    """labels_gh's board on the stock FakeGh — no sweep answer."""
    board = labels_gh().labelled[M1]
    return FakeGh(labelled={M1: board})


if __name__ == "__main__":
    unittest.main()
