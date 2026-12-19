"""The board reconciler's flags as journal events (issue
#1183): the emission form, proven against the #1140 fixture
board's flag forms.

The episode discipline is the acceptance shape: a flag fires
once when its episode opens, stands latched and silent while
it stands, and fires again only after a run finds it cleared
and it recurs. The journal half is proven by appending a
firing into a real journal and reading it back from the
journal itself.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.boardstate import BoardIssue, reconcile_board  # noqa: E402
from gameright.signal.flagemit import (  # noqa: E402
    KIND, emit_flags, flag_key, parse_board_desks,
)
from gameright.signal.journal import open_journal  # noqa: E402
from gameright.signal.router import ORCHESTRATOR  # noqa: E402

R = "ViraXVespa/GameRight"
DD = "ViraXVespa/DepthDriver"
NOW = 1_800_000_000.0
DAY = 86400.0
DESKS = {R: "GameRight"}


def unnamed(number: int, repo: str = R) -> BoardIssue:
    """The blocked-unnamed form: a `blocked` label, links read
    and empty, no bar named on the face."""
    return BoardIssue(
        repo=repo, number=number, title=f"Specimen {number}",
        labels=("blocked",), body="A specimen face naming no bar.\n\n## Acceptance\n\nThe specimen's stated act stands read back.",
        created_at=NOW - 10 * DAY, blocked_by=(),
    )


def plan_for(*issues: BoardIssue):
    return reconcile_board(list(issues), NOW)


class FiringForm(unittest.TestCase):
    def test_first_sight_fires_the_event_and_both_signals(self):
        plan = plan_for(unnamed(42))
        self.assertEqual(len(plan.flags), 1)
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        self.assertEqual(len(emission.events), 1)
        event = emission.events[0]
        self.assertEqual(event.type, KIND)
        self.assertEqual(event.provenance, "derived")
        self.assertEqual(event.ingress, "reconciler")
        self.assertEqual(event.repo, R)
        self.assertEqual(event.sub_contact, "GameRight")
        self.assertEqual(event.refs["board"], R)
        self.assertEqual(event.refs["issue"], 42)
        self.assertEqual(event.refs["flag"], "blocked-unnamed")
        self.assertEqual(event.refs["desk"], "GameRight")
        self.assertTrue(event.source_key.startswith(f"triage-flag:{R}#42:blocked-unnamed:"))
        receivers = [s.receiver for s in emission.signals]
        self.assertEqual(receivers, ["GameRight", ORCHESTRATOR])
        self.assertTrue(all(s.kind == KIND for s in emission.signals))
        self.assertEqual(emission.fired, [f"{R}#42:blocked-unnamed"])

    def test_evidence_stands_whole_in_the_source_record(self):
        plan = plan_for(unnamed(42))
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        event = emission.events[0]
        # The source record is hashed into the event; its shape
        # is read back through the journal in the read-back
        # test — here the refs and summary carry the flag.
        self.assertIn("blocked-unnamed", event.summary)
        self.assertIn(f"{R}#42", event.summary)
        self.assertTrue(event.source_hash)


class EpisodeLatch(unittest.TestCase):
    def test_standing_flag_latches_and_stays_silent(self):
        plan = plan_for(unnamed(42))
        _first, state = emit_flags(plan, {}, NOW, DESKS)
        second, state = emit_flags(plan, state, NOW + 1800.0, DESKS)
        self.assertEqual(second.events, [])
        self.assertEqual(second.signals, [])
        self.assertEqual(second.latched, [f"{R}#42:blocked-unnamed"])
        self.assertEqual(second.cleared, [])

    def test_cleared_episode_closes_and_a_recurrence_refires(self):
        plan = plan_for(unnamed(42))
        _first, state = emit_flags(plan, {}, NOW, DESKS)
        empty = plan_for()
        cleared_run, state = emit_flags(empty, state, NOW + 1800.0, DESKS)
        self.assertEqual(cleared_run.cleared, [f"{R}#42:blocked-unnamed"])
        self.assertEqual(state, {})
        refired, _state = emit_flags(plan, state, NOW + 3600.0, DESKS)
        self.assertEqual(len(refired.events), 1)
        # A new episode keys a new source key: the journal does
        # not dedupe the recurrence into the first firing.
        self.assertNotEqual(
            refired.events[0].source_key,
            f"triage-flag:{R}#42:blocked-unnamed:{NOW:.3f}",
        )

    def test_one_board_fires_while_another_latches(self):
        both = plan_for(unnamed(42), unnamed(77, repo=DD))
        desks = {R: "GameRight", DD: "DepthDriver HQ"}
        _first, state = emit_flags(both, {}, NOW, desks)
        only_dd = plan_for(unnamed(77, repo=DD))
        second, _state = emit_flags(only_dd, state, NOW + 1800.0, desks)
        self.assertEqual(second.events, [])
        self.assertEqual(second.latched, [f"{DD}#77:blocked-unnamed"])
        self.assertEqual(second.cleared, [f"{R}#42:blocked-unnamed"])


class DeskDenomination(unittest.TestCase):
    def test_unnamed_board_journals_and_routes_to_the_orchestrator_alone(self):
        plan = plan_for(unnamed(9, repo=DD))
        emission, _state = emit_flags(plan, {}, NOW, DESKS)  # DESKS names no DD desk
        self.assertEqual(len(emission.events), 1)
        self.assertEqual(emission.events[0].refs["desk"], "")
        self.assertEqual([s.receiver for s in emission.signals], [ORCHESTRATOR])

    def test_desks_record_refuses_malformed_denominations(self):
        self.assertEqual(parse_board_desks({R: "GameRight"}), {R: "GameRight"})
        for bad in ({}, {"GameRight": "GameRight"}, {R: ""}, {R: 7}, []):
            with self.assertRaises(ValueError):
                parse_board_desks(bad)


def umbrella(number: int, repo: str = R, **kw) -> BoardIssue:
    """A family's head, standing whole: it carries its
    milestone, so it draws no flag of its own."""
    kw.setdefault("title", f"Umbrella {number}")
    kw.setdefault("labels", ("priority:high",))
    kw.setdefault("body", "The family's umbrella.\n\n## Acceptance\n\nThe specimen's stated act stands read back.")
    kw.setdefault("created_at", NOW - 10 * DAY)
    kw.setdefault("blocked_by", ())
    kw.setdefault("parent", ())
    kw.setdefault("milestone", "M6")
    return BoardIssue(repo=repo, number=number, **kw)


def bare_family(number: int, repo: str = R, **kw) -> BoardIssue:
    """The grouping specimen (issue #1181): a filing standing
    in a family by parentage — a sub-issue of the open
    umbrella #900 — and carrying no milestone: the family
    standing bare on the milestone axis."""
    kw.setdefault("title", f"Specimen {number}")
    kw.setdefault("labels", ("priority:high",))
    kw.setdefault("body", "A specimen face, filed under its umbrella.\n\n## Acceptance\n\nThe specimen's stated act stands read back.")
    kw.setdefault("created_at", NOW - 10 * DAY)
    kw.setdefault("blocked_by", ())
    kw.setdefault("parent", (900,))
    return BoardIssue(repo=repo, number=number, **kw)


def family_plan(member: BoardIssue, head: int = 900):
    return plan_for(umbrella(head), member)


class GroupingEmission(unittest.TestCase):
    """The grouping kinds (issue #1181) fire through the same
    emission form: no second path — a bare-family filing's
    flag is a triage.flagged episode like any other, its
    evidence carrying the grouping facts whole."""

    def test_a_bare_family_filing_fires_the_grouping_kind(self):
        plan = family_plan(bare_family(42))
        self.assertEqual([f.form for f in plan.flags], ["grouping-no-milestone"])
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        self.assertEqual(len(emission.events), 1)
        event = emission.events[0]
        self.assertEqual(event.type, KIND)
        self.assertEqual(event.refs["flag"], "grouping-no-milestone")
        self.assertEqual(emission.fired, [f"{R}#42:grouping-no-milestone"])

    def test_the_grouping_evidence_stands_in_the_source_record(self):
        # The source record is the event's hash basis (the
        # envelope's form): the hash commits to the evidence
        # whole, so a read whose grouping facts differ —
        # another parent, a milestone standing — commits to a
        # different hash, and the same read commits to the
        # same one.
        plan = family_plan(bare_family(42))
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        event = emission.events[0]
        self.assertTrue(event.source_hash)
        self.assertIn("carries no milestone", event.summary)
        again, _state = emit_flags(plan, {}, NOW, DESKS)
        self.assertEqual(again.events[0].source_hash, event.source_hash)
        other_parent, _state = emit_flags(
            family_plan(bare_family(42, parent=(901,)), head=901), {}, NOW, DESKS)
        self.assertNotEqual(other_parent.events[0].source_hash, event.source_hash)

    def test_a_grouped_filing_raises_nothing(self):
        plan = family_plan(bare_family(42, milestone="M6"))
        self.assertEqual(plan.flags, [])
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        self.assertEqual(emission.events, [])
        self.assertEqual(emission.signals, [])

    def test_the_door_evidence_stands_in_the_source_record(self):
        # The narrowed axis's door form (issue #1230): the
        # source record carries the door read whole, so it is
        # committed in the event's hash — the same read
        # commits to the same hash, and a read whose door
        # facts differ (another miss named) commits to a
        # different one.
        from gameright.signal.boardstate import DoorReading
        plan = family_plan(bare_family(
            42, milestone="M6",
            door_read=DoorReading(record=("none", "door:router"),
                                  miss=("door", "router"))))
        self.assertEqual([f.form for f in plan.flags], ["grouping-undeclared-door"])
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        event = emission.events[0]
        self.assertEqual(event.refs["flag"], "grouping-undeclared-door")
        again, _state = emit_flags(plan, {}, NOW, DESKS)
        self.assertEqual(again.events[0].source_hash, event.source_hash)
        other_miss, _state = emit_flags(family_plan(bare_family(
            42, milestone="M6",
            door_read=DoorReading(record=("row", "core-status"),
                                  miss=("row", "core-status")))), {}, NOW, DESKS)
        self.assertNotEqual(other_miss.events[0].source_hash, event.source_hash)

    def test_the_episode_latches_and_clears_as_the_grouping_is_cured(self):
        bare = family_plan(bare_family(42))
        _first, state = emit_flags(bare, {}, NOW, DESKS)
        latched, state = emit_flags(bare, state, NOW + 1800.0, DESKS)
        self.assertEqual(latched.events, [])
        self.assertEqual(latched.latched, [f"{R}#42:grouping-no-milestone"])
        cured = family_plan(bare_family(42, milestone="M6"))
        cleared_run, state = emit_flags(cured, state, NOW + 3600.0, DESKS)
        self.assertEqual(cleared_run.cleared, [f"{R}#42:grouping-no-milestone"])
        self.assertEqual(state, {})
        refired, _state = emit_flags(bare, state, NOW + 5400.0, DESKS)
        self.assertEqual(len(refired.events), 1)


class JournalReadBack(unittest.TestCase):
    def test_a_firing_reads_back_from_the_journal_itself(self):
        plan = plan_for(unnamed(42))
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        with tempfile.TemporaryDirectory() as tmp:
            journal = open_journal(str(Path(tmp) / "journal.jsonl"))
            for event in emission.events:
                journal.append(event)
            read = journal.read()
            journal.close()
        carried = [ev for _seq, ev in read.events if ev.type == KIND]
        self.assertEqual(len(carried), 1)
        self.assertEqual(carried[0].refs["issue"], 42)
        self.assertEqual(carried[0].refs["flag"], "blocked-unnamed")
        self.assertEqual(flag_key(plan.flags[0]), f"{R}#42:blocked-unnamed")

    def test_a_grouping_firing_reads_back_from_the_journal_itself(self):
        plan = family_plan(bare_family(42))
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        with tempfile.TemporaryDirectory() as tmp:
            journal = open_journal(str(Path(tmp) / "journal.jsonl"))
            for event in emission.events:
                journal.append(event)
            read = journal.read()
            journal.close()
        carried = [ev for _seq, ev in read.events if ev.type == KIND]
        self.assertEqual(len(carried), 1)
        self.assertEqual(carried[0].refs["issue"], 42)
        self.assertEqual(carried[0].refs["flag"], "grouping-no-milestone")
        self.assertEqual(carried[0].source_hash, emission.events[0].source_hash)
        self.assertEqual(flag_key(plan.flags[0]), f"{R}#42:grouping-no-milestone")


if __name__ == "__main__":
    unittest.main()


class FilingEmission(unittest.TestCase):
    """The filing kind (issue #1413) fires through the same
    emission form: a headless filing's flag is a
    triage.flagged episode like any other, and it reads back
    from the journal itself."""

    def headless(self, number: int) -> BoardIssue:
        return BoardIssue(
            repo=R, number=number, title=f"Specimen {number}",
            labels=("priority:low",), body="## The ask\n\nNo head stands.",
            created_at=NOW - 10 * DAY, blocked_by=(),
        )

    def test_a_headless_filing_fires_the_filing_kind(self):
        plan = plan_for(self.headless(43))
        self.assertEqual([f.form for f in plan.flags],
                         ["filing-no-acceptance"])
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        self.assertEqual(len(emission.events), 1)
        event = emission.events[0]
        self.assertEqual(event.type, KIND)
        self.assertEqual(event.refs["flag"], "filing-no-acceptance")
        self.assertEqual(emission.fired, [f"{R}#43:filing-no-acceptance"])
        self.assertEqual(flag_key(plan.flags[0]),
                         f"{R}#43:filing-no-acceptance")

    def test_a_filing_firing_reads_back_from_the_journal_itself(self):
        plan = plan_for(self.headless(43))
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        with tempfile.TemporaryDirectory() as tmp:
            journal = open_journal(str(Path(tmp) / "journal.jsonl"))
            for event in emission.events:
                journal.append(event)
            read = journal.read()
            journal.close()
        carried = [ev for _seq, ev in read.events if ev.type == KIND]
        self.assertEqual(len(carried), 1)
        self.assertEqual(carried[0].refs["issue"], 43)
        self.assertEqual(carried[0].refs["flag"], "filing-no-acceptance")

    def test_the_head_standing_closes_the_episode(self):
        plan = plan_for(self.headless(43))
        _first, state = emit_flags(plan, {}, NOW, DESKS)
        cured_issue = self.headless(43)
        cured_issue.body += ("\n\n## Acceptance\n\n"
                             "The stated act stands read back.")
        cleared_run, state = emit_flags(
            plan_for(cured_issue), state, NOW + 1800.0, DESKS)
        self.assertEqual(cleared_run.cleared,
                         [f"{R}#43:filing-no-acceptance"])
        self.assertEqual(state, {})
