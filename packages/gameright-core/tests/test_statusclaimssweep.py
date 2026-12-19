"""``gameright status claims-sweep`` and ``gameright
status claims-event`` (issue #837): the acting half of
the claims surface. The sweep logic is pure over a
GitHub client, so the fixtures are a fake client whose
board the acts mutate — a second pass reads the board
the first pass left, which is how idempotence is
witnessed: an event arrives, the act lands, the board
reads back changed; a repeat pass changes nothing.
The ledger exclusion is witnessed through the ledger
itself and through the Active Work reader: a marked
sweep comment standing after a claim moves no window.
No test touches live GitHub.
"""
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, mcp, statusactive, statusclaims
from gameright.core import statusclaimssweep as sweep_mod
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry

NOW = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)
BOT = {"login": "github-actions[bot]", "type": "Bot"}
HUMAN = {"login": "vira", "type": "User"}


def stamp(when: datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def comment(body: str, when: datetime, user=HUMAN) -> dict:
    return {"user": user, "body": body, "createdAt": stamp(when)}


def claim_block(agent: str, when: datetime, row: str = "core — batch: b1") -> dict:
    body = f"/claim\nAgent: {agent}\nRow: {row}\nDate: {when.date().isoformat()}\n"
    return comment(body, when)


def release_block(agent: str, when: datetime) -> dict:
    body = f"/release\nAgent: {agent}\nDate: {when.date().isoformat()}\n"
    return comment(body, when)


def issue(number: int, comments=(), labels=(), state: str = "open") -> dict:
    return {
        "number": number,
        "state": state,
        "labels": list(labels),
        "comments": list(comments),
    }


class FakeGh:
    """A board the acts mutate: a posted comment lands
    on the issue as the bot's, a label act moves the
    issue's labels — so a second pass reads the board
    the first pass left."""

    def __init__(self, issues=(), prs=(), board=("claimed",)):
        self.issues = {rec["number"]: rec for rec in issues}
        self.prs = list(prs)
        self.board = list(board) if board is not None else None
        self.posted: list[tuple[int, str]] = []
        self.added: list[tuple[int, str]] = []
        self.removed: list[tuple[int, str]] = []
        self.created: list[str] = []

    def open_issues(self):
        return [rec for rec in self.issues.values() if rec["state"] == "open"]

    def labelled_issues(self, label):
        return [rec for rec in self.issues.values() if label in rec["labels"]]

    def issue(self, n):
        return self.issues.get(n)

    def open_prs(self):
        return self.prs

    def comment(self, n, body):
        self.posted.append((n, body))
        self.issues[n]["comments"].append(
            {"user": dict(BOT), "body": body, "createdAt": stamp(NOW)}
        )

    def add_label(self, n, label):
        self.added.append((n, label))
        if label not in self.issues[n]["labels"]:
            self.issues[n]["labels"].append(label)

    def remove_label(self, n, label):
        self.removed.append((n, label))
        if label in self.issues[n]["labels"]:
            self.issues[n]["labels"].remove(label)

    def board_labels(self):
        return self.board

    def create_label(self, label):
        self.created.append(label)
        if self.board is not None:
            self.board.append(label)
        return True


def sweep(gh, dry_run=False):
    return sweep_mod.ClaimsSweep(gh, dict(sweep_mod.DEFAULTS), NOW).sweep(
        dry_run=dry_run
    )


class LabelReconciliationTests(unittest.TestCase):
    def test_a_live_claim_without_its_labels_is_labelled(self):
        gh = FakeGh([issue(7, [claim_block("hq", NOW - timedelta(hours=2))])])
        self.assertEqual(sweep(gh), [(7, "labelled+active-labelled")])
        self.assertEqual(gh.added, [(7, "claimed"), (7, "active")])
        self.assertEqual(gh.posted, [])

    def test_the_board_labels_are_created_when_the_board_lacks_them(self):
        gh = FakeGh(
            [issue(7, [claim_block("hq", NOW - timedelta(hours=2))])],
            board=[],
        )
        self.assertEqual(sweep(gh), [(7, "labelled+active-labelled")])
        self.assertEqual(gh.created, ["claimed", "active"])

    def test_a_live_claim_with_its_labels_is_held_and_untouched(self):
        gh = FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=2))],
                  labels=["claimed", "active"])
        ])
        self.assertEqual(sweep(gh), [(7, "held")])
        self.assertEqual((gh.posted, gh.added, gh.removed), ([], [], []))

    def test_a_live_claim_missing_only_its_active_label_gets_it(self):
        # The pair's first mismatch form (issue #1184): a
        # hold the pre-pair claim act left standing —
        # claimed without active — is completed, not
        # disturbed.
        gh = FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=2))],
                  labels=["claimed"])
        ])
        self.assertEqual(sweep(gh), [(7, "active-labelled")])
        self.assertEqual(gh.added, [(7, "active")])
        self.assertEqual(gh.posted, [])

    def test_a_released_claims_label_comes_off_silently(self):
        gh = FakeGh([
            issue(7, [
                claim_block("hq", NOW - timedelta(hours=5)),
                release_block("hq", NOW - timedelta(hours=1)),
            ], labels=["claimed"])
        ])
        self.assertEqual(sweep(gh), [(7, "label-removed (released)")])
        self.assertEqual(gh.posted, [])

    def test_a_released_claims_pair_comes_off_together(self):
        gh = FakeGh([
            issue(7, [
                claim_block("hq", NOW - timedelta(hours=5)),
                release_block("hq", NOW - timedelta(hours=1)),
            ], labels=["claimed", "active"])
        ])
        self.assertEqual(
            sweep(gh),
            [(7, "label-removed (released)"
                 "+active-label-removed (released)")],
        )
        self.assertEqual(gh.removed, [(7, "claimed"), (7, "active")])
        self.assertEqual(gh.posted, [])

    def test_a_label_with_no_claim_under_it_comes_off(self):
        gh = FakeGh([issue(7, [comment("just a note", NOW)], labels=["claimed"])])
        self.assertEqual(sweep(gh), [(7, "label-removed (no claim)")])

    def test_an_active_label_with_no_claim_under_it_comes_off(self):
        # The pair's second mismatch form: the companion
        # standing alone, with no hold under it at all.
        gh = FakeGh([issue(7, [comment("just a note", NOW)], labels=["active"])])
        self.assertEqual(
            sweep(gh), [(7, "active-label-removed (no claim)")]
        )
        self.assertEqual(gh.removed, [(7, "active")])

    def test_a_closed_issue_wearing_the_label_loses_it(self):
        gh = FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=2))],
                  labels=["claimed"], state="closed")
        ])
        self.assertEqual(sweep(gh), [(7, "closed-label-removed")])
        self.assertEqual(gh.removed, [(7, "claimed")])

    def test_a_closed_issue_wearing_the_pair_loses_both(self):
        gh = FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=2))],
                  labels=["claimed", "active"], state="closed")
        ])
        self.assertEqual(
            sweep(gh),
            [(7, "closed-label-removed+closed-active-label-removed")],
        )
        self.assertEqual(gh.removed, [(7, "claimed"), (7, "active")])

    def test_an_issue_with_nothing_claim_shaped_is_not_walked(self):
        gh = FakeGh([issue(7, [comment("just a note", NOW)])])
        self.assertEqual(sweep(gh), [])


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
                claim_block("hq", NOW - timedelta(hours=3)),
                claim_block("cutter", NOW - timedelta(hours=2),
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


class EventTests(unittest.TestCase):
    def handler(self, gh):
        return sweep_mod.ClaimsSweep(gh, dict(sweep_mod.DEFAULTS), NOW)

    def event(self, body, user=HUMAN, issue_extra=None, name="issue_comment"):
        iss = {"number": 7}
        if issue_extra:
            iss.update(issue_extra)
        return name, {
            "action": "created",
            "issue": iss,
            "comment": {"user": user, "body": body},
        }

    def test_a_posted_claim_gets_its_label_pair(self):
        block = claim_block("hq", NOW)
        gh = FakeGh([issue(7, [block])])
        name, event = self.event(block["body"])
        self.assertEqual(
            self.handler(gh).handle_event(name, event),
            (7, "labelled+active-labelled"),
        )

    def test_a_posted_release_reconciles_the_label(self):
        rel = release_block("hq", NOW)
        gh = FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=2)), rel],
                  labels=["claimed"])
        ])
        name, event = self.event(rel["body"])
        self.assertEqual(
            self.handler(gh).handle_event(name, event),
            (7, "label-removed (released)"),
        )

    def test_a_claim_posted_into_a_collision_names_it(self):
        block = claim_block("cutter", NOW, row="core — batch: b2")
        gh = FakeGh([
            issue(7, [
                claim_block("hq", NOW - timedelta(hours=2)), block,
            ], labels=["claimed", "active"])
        ])
        name, event = self.event(block["body"])
        self.assertEqual(
            self.handler(gh).handle_event(name, event),
            (7, "collision-named"),
        )

    def test_a_bot_comment_is_ignored(self):
        gh = FakeGh([issue(7, [])])
        name, event = self.event("/claim\nAgent: x\n", user=BOT)
        self.assertEqual(
            self.handler(gh).handle_event(name, event),
            (7, "ignored (bot)"),
        )

    def test_a_plain_comment_is_ignored_and_acts_nothing(self):
        gh = FakeGh([issue(7, [claim_block("hq", NOW)], labels=[])])
        name, event = self.event("just a progress note")
        self.assertEqual(
            self.handler(gh).handle_event(name, event), (7, "ignored")
        )
        self.assertEqual((gh.posted, gh.added, gh.removed), ([], [], []))

    def test_a_malformed_claim_is_ignored_with_its_reason(self):
        gh = FakeGh([issue(7, [])])
        name, event = self.event("/claim\nRow: core — batch: b\n")
        self.assertEqual(
            self.handler(gh).handle_event(name, event),
            (7, "ignored (malformed)"),
        )

    def test_a_comment_on_a_pull_request_is_ignored(self):
        gh = FakeGh([issue(7, [])])
        name, event = self.event(
            "/claim\nAgent: hq\nRow: core — batch: b\nDate: 2026-12-16\n",
            issue_extra={"pull_request": {"url": "x"}},
        )
        self.assertEqual(
            self.handler(gh).handle_event(name, event),
            (7, "ignored (pull request)"),
        )

    def test_an_issue_closing_removes_the_label(self):
        gh = FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=2))],
                  labels=["claimed"], state="closed")
        ])
        event = {"action": "closed", "issue": {"number": 7}}
        self.assertEqual(
            self.handler(gh).handle_event("issues", event),
            (7, "closed-label-removed"),
        )

    def test_an_issue_closing_without_the_label_is_nothing(self):
        gh = FakeGh([issue(7, [], state="closed")])
        event = {"action": "closed", "issue": {"number": 7}}
        self.assertEqual(
            self.handler(gh).handle_event("issues", event), (7, "nothing")
        )


class ConfigTests(unittest.TestCase):
    def test_the_flat_file_reads(self):
        cfg = sweep_mod.parse_config("label: held-by\n")
        self.assertEqual(cfg["label"], "held-by")
        self.assertEqual(cfg["active_label"], "active")

    def test_the_pair_reads_from_the_file(self):
        cfg = sweep_mod.parse_config(
            "label: held-by\nactive_label: working\n"
        )
        self.assertEqual(cfg["label"], "held-by")
        self.assertEqual(cfg["active_label"], "working")

    def test_an_empty_label_refuses(self):
        with self.assertRaises(ValueError):
            sweep_mod.parse_config("label:\n")

    def test_an_empty_active_label_refuses(self):
        with self.assertRaises(ValueError):
            sweep_mod.parse_config("active_label:\n")


class HandlerTests(unittest.TestCase):
    def run_handler(self, handler, args, env, event=None):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        name = "claims-sweep" if handler is sweep_mod.claims_sweep else "claims-event"
        ctx = Context(registry.get("status", name), args, out, registry)
        full_env = dict(env)
        if event is not None:
            full_env.update(event)
        with mock.patch.dict(os.environ, full_env, clear=True):
            status, fields = handler(ctx)
        return status, fields, out.buffered

    def test_no_repo_refuses(self):
        args = SimpleNamespace(repo="", root="", dry_run=False)
        status, fields, lines = self.run_handler(
            sweep_mod.claims_sweep, args, {}
        )
        self.assertEqual((status, fields["error"]), ("FAIL", "no-repo"))
        self.assertTrue(any("Nothing was swept" in line for line in lines))

    def test_no_token_refuses(self):
        args = SimpleNamespace(repo="owner/repo", root="", dry_run=False)
        status, fields, _ = self.run_handler(sweep_mod.claims_sweep, args, {})
        self.assertEqual((status, fields["error"]), ("FAIL", "no-token"))

    def test_a_bad_settings_file_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / ".github" / "claims-sweep.yml"
            config.parent.mkdir(parents=True)
            config.write_text("label:\n", encoding="utf-8")
            args = SimpleNamespace(repo="owner/repo", root=tmp, dry_run=False)
            status, fields, _ = self.run_handler(
                sweep_mod.claims_sweep, args, {"GITHUB_TOKEN": "x"}
            )
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-config"))

    def test_an_off_board_is_named_off_and_nothing_is_swept(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "design" / "status.yaml"
            config.parent.mkdir(parents=True)
            config.write_text("claims_mode: off\n", encoding="utf-8")
            args = SimpleNamespace(repo="owner/repo", root=tmp, dry_run=False)
            status, fields, lines = self.run_handler(
                sweep_mod.claims_sweep, args, {"GITHUB_TOKEN": "x"}
            )
        self.assertEqual((status, fields["state"]), ("PASS", "off"))
        self.assertTrue(any("claims mode is off" in line for line in lines))

    def test_the_event_handler_refuses_without_an_event(self):
        args = SimpleNamespace(repo="owner/repo", root="")
        status, fields, _ = self.run_handler(
            sweep_mod.claims_event, args, {"GITHUB_TOKEN": "x"}
        )
        self.assertEqual((status, fields["error"]), ("FAIL", "no-event"))


class RegistrationTests(unittest.TestCase):
    def test_both_commands_register_as_writes(self):
        registry = Registry()
        definitions.register(registry)
        sweep = registry.get("status", "claims-sweep")
        self.assertEqual(
            sweep.handler,
            "gameright.core.statusclaimssweep:claims_sweep",
        )
        event = registry.get("status", "claims-event")
        self.assertEqual(
            event.handler,
            "gameright.core.statusclaimssweep:claims_event",
        )
        self.assertEqual(mcp.ACCESS["status claims-sweep"], "write")
        self.assertEqual(mcp.ACCESS["status claims-event"], "write")


class ClientShapeTests(unittest.TestCase):
    def test_reads_normalize_to_the_ledgers_shapes(self):
        gh = sweep_mod.Gh("owner/repo", "token")
        payload = [{
            "number": 7, "state": "open",
            "labels": [{"name": "claimed"}],
            "user": {"login": "vira"},
        }]
        comments = [{
            "id": 1, "user": {"login": "vira"}, "body": "/claim",
            "created_at": "2026-12-16T10:00:00Z",
        }]
        with mock.patch.object(
            sweep_mod.Gh, "_pages", side_effect=[payload, comments]
        ):
            records = gh.open_issues()
        self.assertEqual(records[0]["labels"], ["claimed"])
        self.assertEqual(
            records[0]["comments"][0]["createdAt"], "2026-12-16T10:00:00Z"
        )


if __name__ == "__main__":
    unittest.main()
