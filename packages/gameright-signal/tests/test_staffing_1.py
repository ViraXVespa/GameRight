from __future__ import annotations
from staffingkit import *  # noqa: F401,F403
import unittest
from gameright.signal.sources import CommentRecord, FixtureGitHub, IssueRecord  # noqa: E402
from gameright.signal.staffing import (  # noqa: E402
    DEFAULT_HOLD_SECONDS, buildable_heads, evaluate, issue_claimed,
    open_members, parse_pools,
)
from staffingkit import DESK, POOLS, R, T0, board, finished, started, two_workers


class FiringDirectionTests(unittest.TestCase):
    """Below order with buildable heads standing: the signal
    fires once per episode, after the hold, naming the heads —
    and the firing reads back from the journal event and the
    signals, not from a log."""

    def test_holds_then_fires_once_then_latches(self):
        gh = board()
        state: dict = {}
        # The episode opens: condition stands, hold not yet met.
        report, state = evaluate(POOLS, two_workers(), gh, state, T0)
        self.assertEqual(report.readings[0].action, "holding")
        self.assertEqual(report.events, [])
        # Inside the hold: still silent.
        report, state = evaluate(POOLS, two_workers(), gh, state, T0 + DEFAULT_HOLD_SECONDS - 1)
        self.assertEqual(report.readings[0].action, "holding")
        self.assertEqual(report.events, [])
        # At the hold: fires, once, naming every buildable head.
        report, state = evaluate(POOLS, two_workers(), gh, state, T0 + DEFAULT_HOLD_SECONDS)
        reading = report.readings[0]
        self.assertEqual(reading.action, "fired")
        self.assertEqual(len(report.events), 1)
        event = report.events[0]
        self.assertEqual(event.type, "staffing.understaffed")
        self.assertEqual(event.refs["heads"],
                         [f"{R}#101", f"{R}#102", f"{R}#103"])
        self.assertEqual(event.refs["open"], 2)
        self.assertEqual(event.refs["order"], 5)
        # To the owning desk and to the orchestrator, no one else.
        self.assertEqual([s.receiver for s in report.signals], [DESK, "orchestrator"])
        self.assertTrue(all(s.kind == "staffing.understaffed" for s in report.signals))
        # Latched: the condition still stands, the episode stays silent.
        report, state = evaluate(POOLS, two_workers(), gh, state, T0 + DEFAULT_HOLD_SECONDS + 500)
        self.assertEqual(report.readings[0].action, "latched")
        self.assertEqual(report.events, [])

    def test_episode_resets_when_the_condition_clears(self):
        gh = board()
        state: dict = {}
        _report, state = evaluate(POOLS, two_workers(), gh, state, T0)
        report, state = evaluate(POOLS, two_workers(), gh, state, T0 + DEFAULT_HOLD_SECONDS)
        self.assertEqual(report.readings[0].action, "fired")
        # The pool staffs up to its order: the episode closes.
        staffed = two_workers() + [started("w3", T0), started("w4", T0), started("w5", T0)]
        report, state = evaluate(POOLS, staffed, gh, state, T0 + DEFAULT_HOLD_SECONDS + 10)
        self.assertEqual(report.readings[0].action, "silent")
        self.assertEqual(state["GameRight pool"], {"since": None, "fired": False})
        # Workers dissolve again: a NEW episode opens, holds, and fires anew.
        _report, state = evaluate(POOLS, two_workers(), gh, state, T0 + DEFAULT_HOLD_SECONDS + 20)
        report, state = evaluate(POOLS, two_workers(), gh, state,
                                 T0 + 2 * DEFAULT_HOLD_SECONDS + 20)
        self.assertEqual(report.readings[0].action, "fired")
        self.assertEqual(len(report.events), 1)


class SilentDirectionTests(unittest.TestCase):
    """Staffed to order, or no buildable head standing: silent
    across the same window the firing direction fires in."""

    def test_staffed_to_order_stays_silent(self):
        gh = board()
        workers = [started(f"w{n}", T0) for n in range(1, 6)]
        state: dict = {}
        for at in (T0, T0 + DEFAULT_HOLD_SECONDS, T0 + 5 * DEFAULT_HOLD_SECONDS):
            report, state = evaluate(POOLS, workers, gh, state, at)
            self.assertEqual(report.readings[0].action, "silent")
            self.assertEqual(report.events, [])
            self.assertEqual(report.signals, [])

    def test_no_buildable_work_stays_silent(self):
        gh = board(heads=0)
        state: dict = {}
        for at in (T0, T0 + DEFAULT_HOLD_SECONDS, T0 + 5 * DEFAULT_HOLD_SECONDS):
            report, state = evaluate(POOLS, two_workers(), gh, state, at)
            self.assertEqual(report.readings[0].open_count, 2)
            self.assertEqual(report.readings[0].heads, [])
            self.assertEqual(report.readings[0].action, "silent")
            self.assertEqual(report.events, [])

    def test_finished_workers_do_not_count(self):
        gh = board()
        workers = two_workers() + [started("w3", T0), finished("w3", T0 + 5),
                                   started("w4", T0), finished("w4", T0 + 6),
                                   started("w5", T0), finished("w5", T0 + 7)]
        members = open_members(workers, POOLS[0])
        self.assertEqual(sorted(members), ["w1", "w2"])


class BuildableSetTests(unittest.TestCase):
    """The buildable set in the board's own staging terms."""

    def _issue(self, number: int, **kw) -> IssueRecord:
        return IssueRecord(repo=R, number=number, title=f"i{number}", state="open", **kw)

    def test_wait_labels_and_closed_are_not_buildable(self):
        gh = FixtureGitHub(now=T0)
        gh.add_issue(self._issue(1, labels=("blocked",)))
        gh.add_issue(self._issue(2, labels=("needs-design-decision",)))
        gh.add_issue(self._issue(3, labels=("awaiting-verdict",)))
        gh.add_issue(self._issue(4, labels=("waiting-external",)))
        gh.add_issue(self._issue(5))
        gh.add_issue(self._issue(6))
        gh.close_issue(R, 6)
        heads = buildable_heads(gh, POOLS[0], set())
        self.assertEqual([h.number for h in heads], [5])

    def test_posture_labels_are_not_buildable(self):
        # The posture family (issues #1603, #1607):
        # commissioned-form work — an Audit investigation
        # draws no pool seat, and a blind run's seat is
        # commissioned by its own act — so neither ever
        # stands as a pool's buildable head.
        gh = FixtureGitHub(now=T0)
        gh.add_issue(self._issue(1, labels=("audit",)))
        gh.add_issue(self._issue(2, labels=("blind",)))
        gh.add_issue(self._issue(3))
        heads = buildable_heads(gh, POOLS[0], set())
        self.assertEqual([h.number for h in heads], [3])

    def test_claimed_label_and_live_claim_are_not_buildable(self):
        gh = FixtureGitHub(now=T0)
        gh.add_issue(self._issue(1, labels=("claimed",)))
        gh.add_issue(self._issue(2))
        gh.add_comment(R, 2, "someone", "/claim\n\nAgent: A seat\nRow: build\nDate: 2026-12-17\n")
        gh.add_issue(self._issue(3))
        heads = buildable_heads(gh, POOLS[0], set())
        self.assertEqual([h.number for h in heads], [3])

    def test_a_released_claim_is_buildable_again(self):
        gh = FixtureGitHub(now=T0)
        gh.add_issue(self._issue(1))
        gh.add_comment(R, 1, "someone", "/claim\n\nAgent: A seat\nRow: build\nDate: 2026-12-17\n")
        gh.add_comment(R, 1, "someone", "/release\n\nAgent: A seat\nDate: 2026-12-17\n")
        self.assertFalse(issue_claimed(gh.issue(R, 1)))
        heads = buildable_heads(gh, POOLS[0], set())
        self.assertEqual([h.number for h in heads], [1])

    def test_a_release_by_another_agent_ends_nothing(self):
        issue = self._issue(1, comments=(
            CommentRecord(id="c1", author="x", created_at=1.0, updated_at=1.0,
                          body="/claim\n\nAgent: A seat\nRow: build\nDate: 2026-12-17\n"),
            CommentRecord(id="c2", author="y", created_at=2.0, updated_at=2.0,
                          body="/release\n\nAgent: Another seat\nDate: 2026-12-17\n"),
        ))
        self.assertTrue(issue_claimed(issue))

    def test_a_head_an_open_worker_states_is_staffed(self):
        gh = board()
        workers = [started("w1", T0, ref=f"{R}#101")]
        members = open_members(workers, POOLS[0])
        staffed = set()
        from gameright.signal.staffing import _norm_ref
        for m in members.values():
            key = _norm_ref(m["issue_ref"])
            if key:
                staffed.add(key)
        heads = buildable_heads(gh, POOLS[0], staffed)
        self.assertEqual([h.number for h in heads], [102, 103])
