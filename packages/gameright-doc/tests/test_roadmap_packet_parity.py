from paritykit import *  # noqa: F401,F403
import unittest
from gameright.core import found, statuspacket
from gameright.doc import roadmap as roadmap_mod
from paritykit import AHEAD_BOARD, AHEAD_DONE_BOARD, AHEAD_DONE_SOURCE, AHEAD_SOURCE, ALSO_BOARD, ALSO_CITES_SOURCE, FIELD_SOURCE, MILESTONE_BOARD, MILESTONE_SOURCE, PILLAR_BOARD, PILLAR_SOURCE, STRICT_BOARD, STRICT_FIELD_SOURCE, STRICT_PROSE_SOURCE, doc_verdict, packet_verdict


class ParityTests(unittest.TestCase):
    def assert_parity(self, source, board):
        doc_counts, live, changed, ahead = doc_verdict(source, board)
        packet_counts, derivation = packet_verdict(source, board)
        self.assertEqual(packet_counts, doc_counts)
        self.assertTrue(live)
        self.assertIsNotNone(derivation)
        self.assertEqual(derivation["state"], "live")
        self.assertEqual(derivation["changed"], changed)
        self.assertEqual(derivation.get("ahead", []), ahead)
        return doc_counts

    def test_field_sets_agree_with_the_schema(self):
        # #1276: the packet reader's accepted field sets mirror
        # the schema's own sets in gameright.doc.roadmap. A
        # field the schema gains must fail here, loudly —
        # `ahead` once refused the packet's whole read instead,
        # and the packet fell back to a carried figure, unread.
        self.assertEqual(
            set(roadmap_mod.ITEM_KEYS), statuspacket._ROADMAP_ITEM_KEYS
        )
        group_keys = set()
        for keys in roadmap_mod.GROUP_KEYS.values():
            group_keys.update(keys)
        self.assertEqual(group_keys, statuspacket._ROADMAP_GROUP_KEYS)
        self.assertEqual(
            set(roadmap_mod.SCALAR_TOP_KEYS),
            set(statuspacket._ROADMAP_SCALARS),
        )
        self.assertEqual(
            set(roadmap_mod.SECTION_TOP_KEYS),
            set(statuspacket._ROADMAP_SECTIONS),
        )

    def test_ahead_fixture_agrees(self):
        # #757 through both readers: lead-piece's stored
        # in-progress stands ahead of the board's planned on
        # its stated evidence — both readers count it at the
        # stored state and name it ahead, not changed.
        counts = self.assert_parity(AHEAD_SOURCE, AHEAD_BOARD)
        self.assertEqual(counts["done"], 1)
        self.assertEqual(counts["total"], 2)

    def test_ahead_never_settles_a_stored_done(self):
        # Done is the board's word alone (#757): claimed-piece's
        # stored done over its open issue is honored by neither
        # reader — it derives to planned and stands in changed.
        counts = self.assert_parity(AHEAD_DONE_SOURCE, AHEAD_DONE_BOARD)
        self.assertEqual(counts["done"], 0)
        self.assertEqual(counts["total"], 1)

    def test_milestone_fixture_agrees(self):
        counts = self.assert_parity(MILESTONE_SOURCE, MILESTONE_BOARD)
        self.assertEqual(counts["done"], 1)
        self.assertEqual(counts["total"], 4)
        self.assertEqual(counts["holding_pen"], {"items": 1, "done": 1})

    def test_pillar_fixture_agrees_including_the_stretch_phase(self):
        # Derivation flips this one: stored, core-piece is
        # planned, so the stretch phase has not begun and the
        # counts cover the plan alone (1 of 2). Derived, the
        # plan is done, stretch joins, and both readers must
        # land on 2 of 3 with the phase on.
        counts = self.assert_parity(PILLAR_SOURCE, PILLAR_BOARD)
        self.assertEqual(counts["done"], 2)
        self.assertEqual(counts["total"], 3)
        self.assertEqual(
            counts["stretch"], {"items": 1, "done": 0, "phase": True}
        )
        self.assertEqual(counts["holding_pen"], {"items": 1, "done": 0})

    def test_degradation_agrees(self):
        # #14 never answers: doc's derivation reports not-live
        # and the packet names source-state — and both fall back
        # to the same stored counts.
        board = dict(MILESTONE_BOARD)
        del board[14]
        doc_counts, live, _changed, _ahead = doc_verdict(
            MILESTONE_SOURCE, board
        )
        packet_counts, derivation = packet_verdict(
            MILESTONE_SOURCE, board
        )
        self.assertFalse(live)
        self.assertEqual(packet_counts, doc_counts)
        self.assertIsNotNone(derivation)
        self.assertEqual(derivation["state"], "source-state")
        self.assertIn("open-piece", derivation["reason"])

    def test_also_cites_source_derives_like_the_field_source(self):
        # The invariant of #268, one step removed until doc's
        # collection reads prose: the packet must derive the
        # also-cites source exactly as it derives the same
        # citations carried in the `issue:` field — and doc's
        # reader, driven on the field source, must agree with
        # both. Primary #41 closed + also-cited #43 open makes
        # rel-piece NOT done in every reading.
        field_counts, field_derivation = packet_verdict(
            FIELD_SOURCE, ALSO_BOARD
        )
        prose_counts, prose_derivation = packet_verdict(
            ALSO_CITES_SOURCE, ALSO_BOARD
        )
        self.assertEqual(prose_counts, field_counts)
        self.assertEqual(prose_derivation, field_derivation)
        self.assertEqual(prose_counts["done"], 1)  # plain-piece only
        self.assertEqual(prose_counts["total"], 2)
        doc_counts, live, changed, _ahead = doc_verdict(
            FIELD_SOURCE, ALSO_BOARD
        )
        self.assertTrue(live)
        self.assertEqual(doc_counts, prose_counts)
        self.assertEqual(changed, prose_derivation["changed"])

    def test_strict_consumption_agrees(self):
        # The consumer's strictness is part of the shared shape
        # (#268): after "also cites", only a #N list joined by
        # commas, "and" or "&" is consumed — the #43 later in
        # the prose is a mention. The prose source must derive
        # exactly like the field source naming the consumed set
        # (41, 42): done, even though the mentioned #43 is open
        # and unread by either reader.
        field_counts = self.assert_parity(
            STRICT_FIELD_SOURCE, STRICT_BOARD
        )
        self.assertEqual(field_counts["done"], 1)
        prose_counts, prose_derivation = packet_verdict(
            STRICT_PROSE_SOURCE, STRICT_BOARD
        )
        self.assertEqual(prose_counts, field_counts)
        self.assertEqual(
            prose_derivation, {"state": "live", "changed": ["rel-piece"]}
        )


if __name__ == "__main__":
    unittest.main()
