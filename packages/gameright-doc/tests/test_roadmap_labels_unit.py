from labelskit import *  # noqa: F401,F403
import unittest
from unittest import mock
from gameright.doc import roadmap_labels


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
