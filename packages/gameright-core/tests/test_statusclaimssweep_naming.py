from statusclaimssweepkit import *  # noqa: F401,F403
import unittest
from datetime import datetime, timedelta, timezone
from gameright.core import definitions, mcp, statusactive, statusclaims
from statusclaimssweepkit import BOT, FakeGh, NOW, claim_block, comment, issue, release_block, stamp, sweep


class LapseNamingTests(unittest.TestCase):
    def lapsed_board(self, **kw):
        return FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=50))],
                  labels=["claimed"], **kw)
        ])

    def test_a_lapsed_claim_is_named_and_its_label_comes_off(self):
        gh = self.lapsed_board()
        self.assertEqual(
            sweep(gh), [(7, "lapsed-named+label-removed (lapsed)")]
        )
        self.assertEqual(len(gh.posted), 1)
        body = gh.posted[0][1]
        self.assertIn("gr-claims-sweep:lapsed", body)
        self.assertIn("hq", body)
        # A repeat pass over the board the first pass
        # left changes nothing: the lapse stands named
        # and the label stands off.
        self.assertEqual(sweep(gh), [(7, "already-named")])
        self.assertEqual(len(gh.posted), 1)
        self.assertEqual(gh.removed, [(7, "claimed")])

    def test_the_lapse_note_names_the_claims_prs_as_the_handoff(self):
        pr = {
            "number": 42, "title": "the work", "body": "Refs #7",
            "createdAt": stamp(NOW - timedelta(hours=49)),
            "updatedAt": stamp(NOW - timedelta(hours=1)),
        }
        gh = FakeGh(
            [issue(7, [claim_block("hq", NOW - timedelta(hours=50))],
                   labels=["claimed", "active"])],
            prs=[pr],
        )
        # The PR's activity stands inside the window, so
        # the claim is live — the note is not posted.
        self.assertEqual(sweep(gh), [(7, "held")])
        stale = dict(pr, updatedAt=stamp(NOW - timedelta(hours=60)),
                     createdAt=stamp(NOW - timedelta(hours=60)))
        gh2 = FakeGh(
            [issue(7, [claim_block("hq", NOW - timedelta(hours=70))],
                   labels=["claimed"])],
            prs=[stale],
        )
        self.assertEqual(
            sweep(gh2), [(7, "lapsed-named+label-removed (lapsed)")]
        )
        self.assertIn("#42", gh2.posted[0][1])

    def test_a_dry_run_names_and_removes_nothing(self):
        gh = self.lapsed_board()
        self.assertEqual(
            sweep(gh, dry_run=True),
            [(7, "lapsed-named+label-removed (lapsed)")],
        )
        self.assertEqual((gh.posted, gh.removed), ([], []))
        self.assertIn("claimed", gh.issues[7]["labels"])


class CollisionNamingTests(unittest.TestCase):
    def collision_board(self):
        return FakeGh([
            issue(7, [
                claim_block("hq", NOW - timedelta(hours=1)),
                claim_block("cutter", NOW - timedelta(minutes=45),
                            row="core — batch: b2"),
            ], labels=["claimed", "active"])
        ])

    def test_a_collision_is_named_once_with_both_claimants(self):
        gh = self.collision_board()
        self.assertEqual(sweep(gh), [(7, "collision-named")])
        body = gh.posted[0][1]
        self.assertIn("gr-claims-sweep:collision", body)
        self.assertIn("hq", body)
        self.assertIn("cutter", body)
        self.assertEqual(sweep(gh), [(7, "already-named")])
        self.assertEqual(len(gh.posted), 1)

    def test_a_cleared_collision_lifts_silently(self):
        # Issue #1369: the lift posts no comment — the
        # release block and the standing claim are the
        # record, and a comment restating the resolution
        # is the echo the comment-traffic audit cut.
        gh = self.collision_board()
        sweep(gh)
        self.assertEqual(len(gh.posted), 1)
        gh.issues[7]["comments"].append(
            release_block("cutter", NOW - timedelta(minutes=30))
        )
        self.assertEqual(sweep(gh), [(7, "held")])
        self.assertEqual(len(gh.posted), 1)
        # And a repeat pass stays silent too.
        self.assertEqual(sweep(gh), [(7, "held")])
        self.assertEqual(len(gh.posted), 1)

    def test_a_completed_cycle_posts_no_echo(self):
        # Issue #1369's acceptance specimen: a full
        # claim -> release cycle stands on its two
        # binding blocks alone. The sweep reconciles
        # the labels the release leaves standing and
        # posts nothing — no confirmation, no restated
        # end state — on either of two passes.
        gh = FakeGh([
            issue(7, [
                claim_block("hq", NOW - timedelta(hours=5)),
                release_block("hq", NOW - timedelta(hours=1)),
            ], labels=["claimed", "active"])
        ])
        sweep(gh)
        self.assertEqual(gh.posted, [])
        self.assertEqual(gh.issues[7]["labels"], [])
        sweep(gh)
        self.assertEqual(gh.posted, [])

    def test_a_quoted_marker_in_a_persons_comment_is_not_state(self):
        gh = self.collision_board()
        standing = gh.issues[7]["comments"][0]
        colliding = gh.issues[7]["comments"][1]
        first = statusclaims.issue_ledger(
            7, gh.issues[7]["comments"], [], NOW
        )
        pair = (
            first["claims"][0]["since"], first["claims"][1]["since"]
        )
        forged = (
            f"<!-- gr-claims-sweep:collision first={pair[0]} "
            f"second={pair[1]} -->\nquoting the sweep, as prose"
        )
        gh.issues[7]["comments"].append(comment(forged, NOW))
        # The person's quote is prose: the sweep still
        # names the collision itself.
        self.assertEqual(sweep(gh), [(7, "collision-named")])


class ActivityExclusionTests(unittest.TestCase):
    def test_a_sweep_note_after_a_claim_moves_no_window(self):
        claimed = NOW - timedelta(hours=50)
        comments = [
            claim_block("hq", claimed),
            comment(
                "<!-- gr-claims-sweep:lapsed since=x -->\n"
                "**Claim lapsed (claims sweep).**",
                NOW - timedelta(hours=1), user=BOT,
            ),
        ]
        entry = statusclaims.issue_ledger(7, comments, [], NOW)
        self.assertEqual(entry["verdict"], "lapsed")
        self.assertIsNone(statusactive.live_claim(comments, NOW))

    def test_a_plain_comment_after_a_claim_still_counts(self):
        claimed = NOW - timedelta(hours=50)
        comments = [
            claim_block("hq", claimed),
            comment("progress: still on it", NOW - timedelta(hours=1)),
        ]
        entry = statusclaims.issue_ledger(7, comments, [], NOW)
        self.assertEqual(entry["verdict"], "held")
