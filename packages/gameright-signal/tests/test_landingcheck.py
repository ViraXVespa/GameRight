"""The landing-completeness check (issue #1329): the pickup
rule judged mechanically against a board read — a merged
PR's scrap sweeps past the grace, every other state is
named and untouched, and a sweep the discipline refuses
flags in the triage flags' form.

The judgment is judged from scrap records in the caller's
gather shape (fixtures): merged past grace, merged inside
grace, merged without a merge time, open, closed unmerged,
no PR, a refused read, the primary checkout, a detached
worktree. The emission is flagemit's episode discipline: a
flag fires once when its episode opens, stands latched and
silent while it stands, and fires again only after a cycle
finds it cleared and it recurs. The journal half is proven
by appending a firing into a real journal and reading it
back from the journal itself.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.journal import open_journal  # noqa: E402
from gameright.signal.landingcheck import (  # noqa: E402
    CLOSED, FORM_MERGED_STANDING, KIND, MERGED, NAMED, NONE,
    OPEN, SWEEP, UNREADABLE, ScrapRecord, emit_landing_flags,
    judge_scraps, merged_standing_flag,
)
from gameright.signal.router import ORCHESTRATOR  # noqa: E402

R = "ViraXVespa/GameRight"
DD = "ViraXVespa/DepthDriver"
NOW = 1_800_000_000.0
GRACE = 1800.0
DESKS = {R: "GameRight", DD: "DepthDriver HQ"}
CLONE = "/home/x/workspace/GameRight"


def scrap(branch="seat-work", pr=1200, state=MERGED,
          merged_at=NOW - 7200.0, worktree="/wt/seat-work",
          primary=False, repo=R):
    return ScrapRecord(
        repo=repo, clone=CLONE, worktree=worktree, branch=branch,
        pr=pr, pr_state=state, merged_at=merged_at,
        primary=primary)


def actions(dispositions):
    return [d.action for d in dispositions]


class JudgmentTests(unittest.TestCase):
    def test_merged_past_grace_sweeps(self):
        out = judge_scraps([scrap()], NOW, GRACE)
        self.assertEqual(actions(out), [SWEEP])
        self.assertIn("#1200", out[0].reason)

    def test_merged_inside_grace_is_named(self):
        out = judge_scraps([scrap(merged_at=NOW - 60.0)], NOW, GRACE)
        self.assertEqual(actions(out), [NAMED])
        self.assertIn("grace", out[0].reason)

    def test_merged_without_merge_time_is_named(self):
        out = judge_scraps([scrap(merged_at=None)], NOW, GRACE)
        self.assertEqual(actions(out), [NAMED])

    def test_open_pr_is_named_never_swept(self):
        out = judge_scraps([scrap(state=OPEN, merged_at=None)],
                           NOW, GRACE)
        self.assertEqual(actions(out), [NAMED])
        self.assertIn("open", out[0].reason)

    def test_closed_unmerged_is_named(self):
        out = judge_scraps([scrap(state=CLOSED, merged_at=None)],
                           NOW, GRACE)
        self.assertEqual(actions(out), [NAMED])
        self.assertIn("closed unmerged", out[0].reason)

    def test_no_pr_is_named(self):
        out = judge_scraps([scrap(pr=None, state=NONE,
                                  merged_at=None)], NOW, GRACE)
        self.assertEqual(actions(out), [NAMED])

    def test_unreadable_is_named(self):
        out = judge_scraps([scrap(pr=None, state=UNREADABLE,
                                  merged_at=None)], NOW, GRACE)
        self.assertEqual(actions(out), [NAMED])
        self.assertIn("refused", out[0].reason)

    def test_primary_checkout_is_named(self):
        out = judge_scraps([scrap(branch="main", pr=None,
                                  state=NONE, merged_at=None,
                                  worktree=CLONE, primary=True)],
                           NOW, GRACE)
        self.assertEqual(actions(out), [NAMED])
        self.assertIn("primary", out[0].reason)

    def test_detached_worktree_is_named(self):
        out = judge_scraps([scrap(branch=None, pr=None, state=NONE,
                                  merged_at=None)], NOW, GRACE)
        self.assertEqual(actions(out), [NAMED])
        self.assertIn("detached", out[0].reason)

    def test_a_standing_set_judges_each_on_its_own_read(self):
        records = [
            scrap(branch="landed", pr=1200),
            scrap(branch="in-flight", pr=1201, state=OPEN,
                  merged_at=None),
            scrap(branch="orphan", pr=None, state=NONE,
                  merged_at=None, worktree=None),
        ]
        out = judge_scraps(records, NOW, GRACE)
        self.assertEqual(actions(out), [SWEEP, NAMED, NAMED])


class EmissionTests(unittest.TestCase):
    def flag(self, branch="seat-work", reason="the worktree is dirty"):
        return merged_standing_flag(scrap(branch=branch), reason)

    def test_flag_form_and_subject(self):
        flag = self.flag()
        self.assertEqual(flag.form, FORM_MERGED_STANDING)
        self.assertEqual(flag.subject, f"{R} branch seat-work")
        self.assertIn("dirty", flag.detail)
        self.assertEqual(flag.pr, 1200)

    def test_fires_once_then_latches_then_clears(self):
        flag = self.flag()
        emission, state = emit_landing_flags([flag], {}, NOW, DESKS)
        self.assertEqual(emission.fired, [flag.key])
        self.assertEqual(len(emission.events), 1)
        event = emission.events[0]
        self.assertEqual(event.type, KIND)
        self.assertEqual(event.ingress, "reconciler")
        self.assertEqual(event.refs["flag"], FORM_MERGED_STANDING)
        self.assertEqual(event.refs["pr"], 1200)
        self.assertEqual(
            {s.receiver for s in emission.signals},
            {"GameRight", ORCHESTRATOR})
        # The same flag standing next cycle: latched, silent.
        emission2, state = emit_landing_flags(
            [flag], state, NOW + 1800.0, DESKS)
        self.assertEqual(emission2.fired, [])
        self.assertEqual(emission2.latched, [flag.key])
        self.assertEqual(emission2.events, [])
        # A cycle without it closes the episode.
        emission3, state = emit_landing_flags(
            [], state, NOW + 3600.0, DESKS)
        self.assertEqual(emission3.cleared, [flag.key])
        # A recurrence is a new episode and fires again.
        emission4, _state = emit_landing_flags(
            [flag], state, NOW + 5400.0, DESKS)
        self.assertEqual(emission4.fired, [flag.key])

    def test_board_without_a_desk_routes_to_the_orchestrator(self):
        flag = merged_standing_flag(
            scrap(repo="ViraXVespa/WhatDwellsBelow-demo",
                  branch="demo-seat"), "the worktree is locked")
        emission, _state = emit_landing_flags([flag], {}, NOW, DESKS)
        self.assertEqual(
            {s.receiver for s in emission.signals}, {ORCHESTRATOR})

    def test_firing_reads_back_from_a_real_journal(self):
        flag = self.flag()
        emission, _state = emit_landing_flags([flag], {}, NOW, DESKS)
        with tempfile.TemporaryDirectory() as td:
            journal = open_journal(str(Path(td) / "journal.jsonl"))
            for event in emission.events:
                journal.append(event)
            read = journal.read()
            journal.close()
        carried = [ev for _seq, ev in read.events if ev.type == KIND]
        self.assertEqual(len(carried), 1)
        self.assertEqual(carried[0].refs["flag"], FORM_MERGED_STANDING)
        self.assertEqual(carried[0].refs["branch"], "seat-work")


if __name__ == "__main__":
    unittest.main()
