"""``gameright status pr-sweep`` (issue #838): the
scheduled PR-verification sweep, the in-repo successor
to DepthDriver's local PR sweeper. The sweep logic is
pure over a GitHub client, so the fixtures are a fake
client recording its acts: the zero-runs block and its
lift, the directive leg (its message assembled from
fragments here too — the literal directive stands
nowhere in this file), the draft and grace exclusions,
the cure axis and its lift, the standing-red cure
trigger (issue #1009) and its pins, the not-ours
label, the settings parse, and the handler's
refusals. The
union-verdict pins (issue #865) drive the dual-event
shape — one name standing in two check suites, the
suites disagreeing — through the sweep's own read
path: a contested head never lifts a standing block,
and the real client's read gathers every run
unfiltered, so no set-aside run is hidden from the
judge. No test touches live GitHub.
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

from gameright.core import definitions, statusprsweep
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry

NOW = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)


def stamp(when: datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def directive_message() -> str:
    """A head message carrying a suppression directive,
    assembled from fragments — never the literal."""
    return "land it " + "[" + "sk" + "ip " + "c" + "i" + "]"


class FakeGh:
    def __init__(self, prs, commits=None, runs=None, comments=None):
        self.prs = prs
        self.commits = commits or {}
        self.runs = runs or {}
        self.comments = comments or {}
        self.posted: list[tuple[int, str]] = []
        self.added: list[tuple[int, str]] = []
        self.removed: list[tuple[int, str]] = []

    def open_prs(self):
        return self.prs

    def pr_comments(self, n):
        return self.comments.get(n, [])

    def comment(self, n, body):
        self.posted.append((n, body))

    def add_label(self, n, label):
        self.added.append((n, label))

    def remove_label(self, n, label):
        self.removed.append((n, label))

    def head_commit(self, sha):
        return self.commits[sha]

    def check_runs(self, sha):
        runs = self.runs.get(sha, [])
        return {"total_count": len(runs), "check_runs": runs}


def make_pr(number=7, head="abc1234", age_minutes=60, draft=False,
            mergeable_state="clean", labels=()):
    return {
        "number": number,
        "draft": draft,
        "head_sha": head,
        "mergeable_state": mergeable_state,
        "labels": list(labels),
        "updated_at": stamp(NOW - timedelta(minutes=age_minutes)),
        "author": "someone",
    }


def commit(message="a plain change", age_minutes=60):
    return {"message": message, "date": stamp(NOW - timedelta(minutes=age_minutes))}


def run(name, conclusion="success", status="completed", age_minutes=10,
        suite=None, run_id=None):
    """One check run in the canonical read's shape, as
    the API carries it: the suite as an object with an
    id, the run's own id beside it."""
    return {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": stamp(NOW - timedelta(minutes=age_minutes)),
        "head_sha": "abc1234",
        "id": run_id,
        "check_suite": {"id": suite} if suite is not None else None,
    }


def green_runs(n):
    return [run(f"job-{i + 1}", age_minutes=10 + i) for i in range(n)]


def sweep(gh, cfg=None):
    return statusprsweep.PrSweep(gh, cfg or dict(statusprsweep.DEFAULTS), now=NOW)


class BlockLegTests(unittest.TestCase):
    def test_zero_runs_past_grace_blocks_and_labels(self):
        gh = FakeGh([make_pr()], commits={"abc1234": commit(age_minutes=20)},
                    runs={"abc1234": []})
        self.assertEqual(sweep(gh).sweep(), [(7, "blocked")])
        self.assertEqual(len(gh.posted), 1)
        self.assertIn("gr-pr-sweep:block", gh.posted[0][1])
        self.assertEqual(gh.added, [(7, "ci-suppressed")])

    def test_zero_runs_within_grace_is_clean(self):
        gh = FakeGh([make_pr(age_minutes=5)], commits={"abc1234": commit(age_minutes=5)},
                    runs={"abc1234": []})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])
        self.assertEqual(gh.posted, [])

    def test_a_draft_at_zero_runs_is_clean(self):
        gh = FakeGh([make_pr(draft=True)], commits={"abc1234": commit()}, runs={"abc1234": []})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])

    def test_runs_present_is_clean(self):
        gh = FakeGh([make_pr()], commits={"abc1234": commit()}, runs={"abc1234": green_runs(9)})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])

    def test_an_old_zero_runs_head_blocks_and_is_cure_ready(self):
        # The composed verdict: past grace and unmoved past the
        # cure window, both namings stand in one pass.
        gh = FakeGh([make_pr()], commits={"abc1234": commit()}, runs={"abc1234": []})
        self.assertEqual(sweep(gh).sweep(), [(7, "blocked+cure-ready")])

    def test_a_directive_blocks_even_with_runs(self):
        gh = FakeGh([make_pr()], commits={"abc1234": commit(directive_message())},
                    runs={"abc1234": green_runs(9)})
        self.assertEqual(sweep(gh).sweep(), [(7, "blocked")])
        self.assertIn("suppression directive", gh.posted[0][1])

    def test_a_standing_block_on_the_same_head_is_not_reposted(self):
        block = {"user": {"type": "Bot"},
                 "body": statusprsweep.marker("block", head="abc1234")}
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit(age_minutes=20)}, runs={"abc1234": []},
                    comments={7: [block]})
        self.assertEqual(sweep(gh).sweep(), [(7, "already-blocked")])
        self.assertEqual(gh.posted, [])

    def test_a_clean_head_lifts_a_standing_block(self):
        block = {"user": {"type": "Bot"},
                 "body": statusprsweep.marker("block", head="old5678")}
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit()}, runs={"abc1234": green_runs(4)},
                    comments={7: [block]})
        self.assertEqual(sweep(gh).sweep(), [(7, "lifted")])
        self.assertIn("gr-pr-sweep:lift", gh.posted[0][1])
        self.assertEqual(gh.removed, [(7, "ci-suppressed")])

    def test_a_label_without_the_sweeps_block_is_not_ours(self):
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit()}, runs={"abc1234": green_runs(4)})
        self.assertEqual(sweep(gh).sweep(), [(7, "label-not-ours")])
        self.assertEqual(gh.posted, [])
        self.assertEqual(gh.removed, [])

    def test_a_marker_in_a_persons_comment_is_prose_not_state(self):
        quoted = {"user": {"login": "someone", "type": "User"},
                  "body": statusprsweep.marker("block", head="abc1234")}
        gh = FakeGh([make_pr()], commits={"abc1234": commit()}, runs={"abc1234": green_runs(4)},
                    comments={7: [quoted]})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])

    def test_dry_run_changes_nothing(self):
        gh = FakeGh([make_pr()], commits={"abc1234": commit(age_minutes=20)},
                    runs={"abc1234": []})
        self.assertEqual(sweep(gh).sweep(dry_run=True), [(7, "blocked")])
        self.assertEqual(gh.posted, [])
        self.assertEqual(gh.added, [])


class CureAxisTests(unittest.TestCase):
    def test_a_conflicted_stale_head_is_named_cure_ready(self):
        gh = FakeGh([make_pr(mergeable_state="dirty")],
                    commits={"abc1234": commit(age_minutes=90)}, runs={"abc1234": green_runs(3)})
        outcome = sweep(gh).sweep()
        self.assertEqual(outcome, [(7, "cure-ready")])
        self.assertIn("gr-pr-sweep:cure", gh.posted[0][1])
        self.assertEqual(gh.added, [(7, "cure-ready")])

    def test_a_conflicted_but_moving_head_is_not_named(self):
        gh = FakeGh([make_pr(mergeable_state="dirty")],
                    commits={"abc1234": commit(age_minutes=10)}, runs={"abc1234": green_runs(3)})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])

    def test_a_settled_red_unmoved_head_is_named_cure_ready(self):
        # Issue #1009's specimen, in fixture form: the
        # head verifies — settled and red — and has not
        # moved past the cure window. No block stands
        # (the head can verify itself); the cure naming
        # carries the standing failures by name.
        runs = [run("prove", conclusion="failure", age_minutes=80),
                run("tests", conclusion="success", age_minutes=80)]
        gh = FakeGh([make_pr()], commits={"abc1234": commit(age_minutes=90)},
                    runs={"abc1234": runs})
        outcome = sweep(gh).sweep()
        self.assertEqual(outcome, [(7, "cure-ready")])
        self.assertEqual(len(gh.posted), 1)
        self.assertIn("gr-pr-sweep:cure", gh.posted[0][1])
        self.assertIn("settled check runs stand **red**", gh.posted[0][1])
        self.assertIn("`prove`", gh.posted[0][1])
        self.assertEqual(gh.added, [(7, "cure-ready")])

    def test_a_settled_red_but_moving_head_is_not_named(self):
        runs = [run("prove", conclusion="failure", age_minutes=5),
                run("tests", conclusion="success", age_minutes=5)]
        gh = FakeGh([make_pr()], commits={"abc1234": commit(age_minutes=10)},
                    runs={"abc1234": runs})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])
        self.assertEqual(gh.posted, [])
        self.assertEqual(gh.added, [])

    def test_an_unsettled_head_is_a_wait_not_a_red_stall(self):
        # A settled failure beside a run still in flight
        # reads unsettled under the union verdict — a
        # wait, not a colour — so no stall is named over
        # it however old the head stands.
        runs = [run("prove", conclusion="failure", age_minutes=80),
                run("tests", conclusion=None, status="in_progress",
                    age_minutes=80)]
        gh = FakeGh([make_pr()], commits={"abc1234": commit(age_minutes=90)},
                    runs={"abc1234": runs})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])
        self.assertEqual(gh.posted, [])

    def test_a_red_head_that_moves_lifts_the_cure_naming(self):
        cure = {"user": {"type": "Bot"},
                "body": statusprsweep.marker("cure", head="old5678",
                                             moved=stamp(NOW - timedelta(hours=3)))}
        runs = [run("prove", conclusion="failure", age_minutes=5)]
        gh = FakeGh([make_pr(labels=("cure-ready",))],
                    commits={"abc1234": commit(age_minutes=5)},
                    runs={"abc1234": runs},
                    comments={7: [cure]})
        self.assertEqual(sweep(gh).sweep(), [(7, "cure-lifted")])
        self.assertEqual(gh.removed, [(7, "cure-ready")])

    def test_a_moved_head_lifts_the_cure_naming(self):
        cure = {"user": {"type": "Bot"},
                "body": statusprsweep.marker("cure", head="old5678",
                                             moved=stamp(NOW - timedelta(hours=3)))}
        gh = FakeGh([make_pr(labels=("cure-ready",))],
                    commits={"abc1234": commit(age_minutes=5)}, runs={"abc1234": green_runs(3)},
                    comments={7: [cure]})
        self.assertEqual(sweep(gh).sweep(), [(7, "cure-lifted")])
        self.assertEqual(gh.removed, [(7, "cure-ready")])


class UnionVerdictTests(unittest.TestCase):
    """The dual-event shape (issue #865) driven through
    the sweep's own read path: one name standing in two
    check suites on one head, the suites disagreeing.
    The union verdict judges the failure and sets the
    green run aside — the sweep never reads such a head
    as green."""

    def standing_block(self):
        return {"user": {"type": "Bot"},
                "body": statusprsweep.marker("block", head="old5678")}

    def test_a_contested_head_holds_a_standing_block(self):
        # The pull_request suite's failure stands older;
        # the push suite's green run stands newer beside
        # it. The newest cluster alone would read green;
        # the union verdict judges the failure.
        runs = [
            run("tests", conclusion="failure", age_minutes=10,
                suite=101, run_id=1),
            run("tests", conclusion="success", age_minutes=9,
                suite=202, run_id=2),
        ]
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit()}, runs={"abc1234": runs},
                    comments={7: [self.standing_block()]})
        # The block holds — the contested head never
        # lifts it — and the cure axis composes beside
        # it: the head also stands settled-red and
        # unmoved past the cure window (issue #1009),
        # so it is named cure-ready in the same pass.
        # The block itself is not reposted.
        self.assertEqual(sweep(gh).sweep(), [(7, "block-held+cure-ready")])
        self.assertEqual(len(gh.posted), 1)
        self.assertIn("gr-pr-sweep:cure", gh.posted[0][1])
        self.assertEqual(gh.removed, [])

    def test_a_contested_head_without_a_block_is_no_finding(self):
        # Red in motion is the merge gate's business:
        # the sweep posts nothing and labels nothing over
        # a head that verifies — even one that verifies
        # red — while the head is still moving (inside
        # the cure window). Standing red past that window
        # is the cure axis's stall (issue #1009), pinned
        # in CureAxisTests below.
        runs = [
            run("tests", conclusion="failure", age_minutes=10,
                suite=101, run_id=1),
            run("tests", conclusion="success", age_minutes=9,
                suite=202, run_id=2),
        ]
        gh = FakeGh([make_pr()], commits={"abc1234": commit(age_minutes=10)},
                    runs={"abc1234": runs})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])
        self.assertEqual(gh.posted, [])
        self.assertEqual(gh.added, [])

    def test_an_unsettled_judged_run_beside_a_failure_is_a_wait(self):
        # Three suites disagree: a settled failure, a
        # judged run still in flight, and a green run
        # set aside. The verdict stands unsettled — a
        # wait, not a colour — and the block holds.
        runs = [
            run("tests", conclusion="failure", age_minutes=10,
                suite=101, run_id=1),
            run("tests", conclusion=None, status="in_progress",
                age_minutes=10, suite=202, run_id=2),
            run("tests", conclusion="success", age_minutes=9,
                suite=303, run_id=3),
        ]
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit()}, runs={"abc1234": runs},
                    comments={7: [self.standing_block()]})
        self.assertEqual(sweep(gh).sweep(), [(7, "block-held")])
        self.assertEqual(gh.posted, [])
        self.assertEqual(gh.removed, [])

    def test_runs_still_in_flight_hold_a_standing_block(self):
        runs = [run("tests", conclusion=None, status="in_progress",
                    age_minutes=5, suite=101, run_id=1)]
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit()}, runs={"abc1234": runs},
                    comments={7: [self.standing_block()]})
        self.assertEqual(sweep(gh).sweep(), [(7, "block-held")])
        self.assertEqual(gh.removed, [])

    def test_agreeing_suites_settled_green_lift_a_standing_block(self):
        runs = [
            run("tests", conclusion="success", age_minutes=10,
                suite=101, run_id=1),
            run("tests", conclusion="success", age_minutes=9,
                suite=202, run_id=2),
        ]
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit()}, runs={"abc1234": runs},
                    comments={7: [self.standing_block()]})
        self.assertEqual(sweep(gh).sweep(), [(7, "lifted")])
        self.assertIn("gr-pr-sweep:lift", gh.posted[0][1])
        self.assertEqual(gh.removed, [(7, "ci-suppressed")])


class RealClientTests(unittest.TestCase):
    def test_the_check_runs_read_gathers_every_run_unfiltered(self):
        gh = statusprsweep.Gh("owner/repo", "token")
        seen = []

        def fake_req(method, path, body=None, params=None):
            seen.append(params)
            return {"total_count": 1, "check_runs": [{"name": "tests"}]}, {}

        gh._req = fake_req
        payload = gh.check_runs("abc1234")
        self.assertEqual(payload["check_runs"], [{"name": "tests"}])
        self.assertEqual(payload["total_count"], 1)
        # filter=all is load-bearing: the endpoint's
        # default latest-per-name collapse would hide a
        # set-aside run from the judge (issue #865).
        self.assertEqual(seen[0]["filter"], "all")


class DirectiveScanTests(unittest.TestCase):
    def test_the_bracketed_forms_match(self):
        for text in ("[sk" + "ip c" + "i]", "[c" + "i sk" + "ip]",
                     "[no " + "c" + "i]", "[sk" + "ip act" + "ions]"):
            self.assertTrue(statusprsweep.carries_directive("x " + text + " y"), text)

    def test_the_trailer_matches_only_at_true(self):
        trailer = "sk" + "ip-" + "checks" + ":"
        self.assertTrue(statusprsweep.carries_directive(trailer + " true"))
        self.assertFalse(statusprsweep.carries_directive(trailer + " false"))

    def test_plain_messages_do_not_match(self):
        self.assertFalse(statusprsweep.carries_directive("fix the skip in the CI parser"))
        self.assertFalse(statusprsweep.carries_directive(""))


class ConfigTests(unittest.TestCase):
    def test_defaults_stand_without_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = statusprsweep.load_config(Path(tmp))
        self.assertEqual(cfg, statusprsweep.DEFAULTS)

    def test_the_flat_file_reads(self):
        cfg = statusprsweep.parse_config("label: hold\ngrace_minutes: 25 # a note\n")
        self.assertEqual(cfg["label"], "hold")
        self.assertEqual(cfg["grace_minutes"], 25)
        self.assertEqual(cfg["cure_label"], "cure-ready")

    def test_an_empty_label_refuses(self):
        with self.assertRaises(ValueError):
            statusprsweep.parse_config("label:\n")


class HandlerTests(unittest.TestCase):
    def run_handler(self, args, env):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(registry.get("status", "pr-sweep"), args, out, registry)
        with mock.patch.dict(os.environ, env, clear=False):
            status, fields = statusprsweep.pr_sweep(ctx)
        return status, fields, out.buffered

    def test_no_repo_refuses(self):
        args = SimpleNamespace(repo="", root="", dry_run=False)
        with mock.patch.dict(os.environ, {}, clear=True):
            status, fields, lines = self.run_handler(args, {})
        self.assertEqual((status, fields["error"]), ("FAIL", "no-repo"))
        self.assertTrue(any("Nothing was swept" in line for line in lines))

    def test_no_token_refuses(self):
        args = SimpleNamespace(repo="owner/repo", root="", dry_run=False)
        with mock.patch.dict(os.environ, {}, clear=True):
            status, fields, _ = self.run_handler(args, {})
        self.assertEqual((status, fields["error"]), ("FAIL", "no-token"))

    def test_a_bad_config_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / ".github" / "pr-sweep.yml"
            config.parent.mkdir(parents=True)
            config.write_text("label:\n", encoding="utf-8")
            args = SimpleNamespace(repo="owner/repo", root=tmp, dry_run=False)
            status, fields, _ = self.run_handler(args, {"GITHUB_TOKEN": "x"})
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-config"))


if __name__ == "__main__":
    unittest.main()
