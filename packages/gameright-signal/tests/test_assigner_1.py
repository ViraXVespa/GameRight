from __future__ import annotations
from assignerkit import *  # noqa: F401,F403
import unittest
from gameright.signal.assigner import (  # noqa: E402
    FORM_COMPARED, FORM_COMPUTED, KIND,
    PoolIssue, Reading, bar_for, compare_dispatch, computed_event,
    compared_event, compute_shadow, parse_standing_order,
    read_declaration,
)
from gameright.signal.conventions import Successor  # noqa: E402
from assignerkit import QUEUE_RECORD, board, issue, shadow


class DeclarationReadingTests(unittest.TestCase):
    def test_named_successor_assignable(self):
        issues = board(issue(10), issue(11), issue(12))
        record = shadow(issues, [12], declaration=Successor(target="GameRight#11"))
        self.assertEqual(record.assigned, 11)
        self.assertEqual(record.source, "declaration")
        self.assertEqual(record.queue.candidate, 12)

    def test_named_successor_held_falls_to_queue(self):
        issues = board(issue(10), issue(11, held_by="Seat A"), issue(12))
        record = shadow(issues, [12], declaration=Successor(target="#11"))
        self.assertEqual(record.declaration.bar, "held by Seat A")
        self.assertEqual(record.assigned, 12)
        self.assertEqual(record.source, "standing-order")

    def test_named_successor_closed(self):
        issues = board(issue(10), issue(12))
        record = shadow(issues, [12], declaration=Successor(target="#11"))
        self.assertIn("does not stand open", record.declaration.bar)
        self.assertEqual(record.assigned, 12)

    def test_queue_form_declaration(self):
        issues = board(issue(10), issue(12))
        decl = Successor(
            target=f"the pool's standing order record, GameRight#{QUEUE_RECORD}"
                   " — its head at the landing")
        record = shadow(issues, [12], declaration=decl)
        self.assertEqual(record.assigned, 12)
        self.assertEqual(record.source, "declaration-queue")

    def test_terminal_declaration(self):
        issues = board(issue(10), issue(12))
        record = shadow(issues, [12], declaration=Successor(terminal=True))
        self.assertIn("terminal", record.declaration.bar)
        self.assertEqual(record.assigned, 12)

    def test_action_declaration_named_not_guessed(self):
        issues = board(issue(10), issue(12))
        record = shadow(issues, [12],
                        declaration=Successor(target="cut the next release"))
        self.assertIn("names an action", record.declaration.bar)
        self.assertEqual(record.assigned, 12)

    def test_no_declaration(self):
        issues = board(issue(10), issue(12))
        record = shadow(issues, [12])
        self.assertIn("no successor declaration", record.declaration.bar)
        self.assertEqual(record.assigned, 12)
        self.assertEqual(record.source, "standing-order")


class QueueReadingTests(unittest.TestCase):
    def test_first_assignable_wins(self):
        issues = board(issue(10), issue(11, labels=("blocked",)),
                       issue(12, blockers=(99,)), issue(13))
        record = shadow(issues, [11, 12, 13])
        self.assertEqual(record.queue.candidate, 13)
        self.assertEqual(record.assigned, 13)

    def test_all_barred_names_the_head(self):
        issues = board(issue(10), issue(11, held_by="Seat A"),
                       issue(12, staffed=True))
        record = shadow(issues, [11, 12])
        self.assertIsNone(record.assigned)
        self.assertIn("#11: held by Seat A", record.queue.bar)
        self.assertIn("2 of 2", record.queue.bar)

    def test_unread_links_bar_named_as_unread(self):
        issues = board(issue(10), issue(11, blockers_read=False))
        record = shadow(issues, [11])
        self.assertIsNone(record.assigned)
        self.assertIn("could not be read", record.queue.bar)

    def test_bar_for_states_each_class(self):
        self.assertEqual(bar_for(issue(1, held_by="A")), "held by A")
        self.assertIn("open worker", bar_for(issue(1, staffed=True)))
        self.assertIn("wait label", bar_for(issue(1, labels=("blocked",))))
        self.assertIn("posture label 'audit'",
                      bar_for(issue(1, labels=("audit",))))
        self.assertIn("posture label 'blind'",
                      bar_for(issue(1, labels=("blind",))))
        self.assertIn("#7", bar_for(issue(1, blockers=(7,))))
        self.assertEqual(bar_for(issue(1)), "")


class StandingOrderParseTests(unittest.TestCase):
    def test_entries_in_order_notes_ignored(self):
        body = (
            "## Standing order\n\n"
            "1. GameRight#1326 — the queue line (its bar, #1295, landed)\n"
            "2. GameRight#1330 — behind #1326\n"
            "- GameRight#1309 — feeds 2 and 3\n\n"
            "## Appended at the seed\n\n"
            "- GameRight#1334 — not the queue\n")
        self.assertEqual(parse_standing_order(body), [1326, 1330, 1309])

    def test_no_block_no_entries(self):
        self.assertEqual(parse_standing_order("nothing here"), [])

    def test_the_records_own_shape_prose_is_not_the_queue(self):
        # The specimen that found the defect (2026-12-19): the queue
        # record's own body — prose naming the standing order before
        # its heading stands, bold-led paragraphs naming other issues,
        # the entries under the heading, an appended section after.
        body = (
            "## What this record is\n\n"
            "The GameRight pool's standing order, standing as board "
            "data: the ordered queue of next items.\n\n"
            "**The grammar.** The queue is the numbered list under "
            "`## Standing order`, in order.\n\n"
            "**Maintenance.** A re-order spoken by the Author is "
            "written here in the same act (GR #1325).\n\n"
            "## Standing order\n\n"
            "1. GameRight#1326 — the queue line\n"
            "2. GameRight#1330 — behind #1326\n"
            "3. GameRight#1309 — the successor wake\n\n"
            "## Appended at the seed — the desk's placement owed\n\n"
            "- GameRight#1334 — not the queue\n")
        self.assertEqual(parse_standing_order(body), [1326, 1330, 1309])

    def test_a_prose_mention_alone_stands_no_queue(self):
        body = ("The standing order is kept elsewhere; see the "
                "record (GR #1348) for it.\n")
        self.assertEqual(parse_standing_order(body), [])


class DeclarationFaceReadTests(unittest.TestCase):
    def test_real_declaration_in_comment_beats_body_phantom(self):
        body = ("## The build\n\nThe successor declarations standing "
                "as data are the inputs.\n")
        comment = ("Successor declaration (§4.2):\n"
                   "- Successor: GameRight#1309\n"
                   "- Owner: GameRight desk\n"
                   "- Trigger: on-merge\n")
        record = read_declaration([body, comment])
        self.assertIsNotNone(record)
        self.assertEqual(record.target, "GameRight#1309")
        self.assertEqual(record.trigger, "on-merge")

    def test_terminal_declaration_read(self):
        record = read_declaration(["Successor: none (terminal)"])
        self.assertIsNotNone(record)
        self.assertTrue(record.terminal)


class ComparisonTests(unittest.TestCase):
    def _record(self, assigned):
        return shadow(board(issue(10), issue(11), issue(12)), [12],
                      declaration=Successor(target="#11")) \
            if assigned else shadow(board(issue(10), issue(11, held_by="A"),
                                          issue(12, held_by="B")), [11, 12])

    def test_agreement(self):
        comparison = compare_dispatch(self._record(True), 11)
        self.assertEqual(comparison.verdict, "agreement")

    def test_desk_chose_differently(self):
        comparison = compare_dispatch(self._record(True), 12)
        self.assertEqual(comparison.verdict, "desk-chose-differently")
        self.assertIn("#12", comparison.detail)

    def test_desk_dispatched_nothing(self):
        comparison = compare_dispatch(self._record(True), None)
        self.assertEqual(comparison.verdict, "desk-dispatched-nothing")

    def test_shadow_could_not_assign(self):
        comparison = compare_dispatch(self._record(False), 12)
        self.assertEqual(comparison.verdict, "shadow-could-not-assign")
        self.assertIn("the data's gap", comparison.detail)
