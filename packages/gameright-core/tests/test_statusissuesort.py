"""Tests for the board-organization actors (issue #841).

The witnesses run the real actors over fixture board
states: an unorganized board goes in, the acts land,
and the rows check — the verifying half, through its
own per-issue read — reads the acted-on issues clean;
an already-organized board changes nothing and says
so. The router's dry run posts nothing; its executed
route posts the /route statement and moves the desk:
label; the named exceptions are never routed.
"""

import io
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from gameright.core import definitions, mcp, statusrows
from gameright.core import statusissuesort as sort_mod
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry

CODEMAP = """# Code map

| System | Live |
|---|---|
| Smoke | `tools/smoke.py`, `depthdriver/` |
| Catalog | `tools/catalog.py` |
| Bench | `tools/bench.py` |
"""

ROUTES = """doors:
  front:
    systems: [Smoke]
doorless_systems:
  - Bench
"""

CFG = {
    "default_desk": "pool",
    "desks": ["hq", "pool"],
    "template_rows": {"benchmark": "bench"},
}


def tables():
    return sort_mod.Tables(
        vocabulary=statusrows.parse_vocabulary(CODEMAP),
        owners=sort_mod.parse_owners(CODEMAP),
        doors={"front": ["Smoke"]},
        doorless={"Bench"},
    )


def record(number, body, labels=(), comments=()):
    return {
        "number": number,
        "state": "open",
        "title": f"issue {number}",
        "labels": list(labels),
        "body": body,
        "comments": [
            {"body": c, "user": {"login": "someone", "type": "User"}}
            for c in comments
        ],
    }


class FakeGh:
    """A mutating board double: acts land on the records
    the way GitHub's would, so a second pass reads the
    board the first left."""

    def __init__(self, issues, files=None):
        self.issues = {r["number"]: r for r in issues}
        self.files = files or {}
        self.posts = []
        self.adds = []
        self.removes = []

    def open_issues(self):
        return [self.issues[n] for n in sorted(self.issues)]

    def issue(self, number):
        return self.issues[number]

    def comment(self, number, body):
        self.posts.append((number, body))
        self.issues[number]["comments"].append(
            {"body": body, "user": {"login": "gameright[bot]", "type": "Bot"}}
        )

    def add_label(self, number, label):
        self.adds.append((number, label))
        labels = self.issues[number]["labels"]
        if label not in labels:
            labels.append(label)

    def remove_label(self, number, label):
        self.removes.append((number, label))
        labels = self.issues[number]["labels"]
        if label in labels:
            labels.remove(label)

    def contents(self, path):
        if path in self.files:
            return self.files[path], "read"
        return None, "absent"


def entry_of(rec):
    return statusrows.issue_entry(
        rec["number"], rec["body"] or "", rec["comments"],
        rec["labels"], {"smoke", "catalog", "bench"},
    )


class SorterWitnessTests(unittest.TestCase):
    def sort(self, issues, dry_run=False):
        gh = FakeGh(issues)
        sorter = sort_mod.IssueSort(gh, CFG, tables())
        report = {
            f"#{n}": outcome
            for n, outcome in sorter.sweep(dry_run=dry_run)
        }
        return gh, report

    def test_missing_row_label_applied_and_default_desk(self):
        gh, report = self.sort(
            [record(1, "Row (predicted): smoke\n\nThe harness work.")]
        )
        self.assertEqual(report["#1"], "row-labelled+desk-defaulted")
        self.assertIn("row:smoke", gh.issues[1]["labels"])
        self.assertIn("desk:pool", gh.issues[1]["labels"])
        body = gh.posts[0][1]
        self.assertIn(sort_mod.SORT_MARK, body)
        self.assertIn("Labels applied", body)
        self.assertIn("`row:smoke`", body)
        self.assertIn("`desk:pool`", body)
        # The verifying check reads the acted-on issue clean.
        self.assertEqual(entry_of(gh.issues[1])["findings"], [])

    def test_disagreement_relabels_to_the_record(self):
        gh, report = self.sort(
            [record(2, "Row (predicted): smoke", labels=["row:catalog", "desk:hq"])]
        )
        self.assertEqual(report["#2"], "row-relabelled")
        self.assertEqual(
            sorted(gh.issues[2]["labels"]), ["desk:hq", "row:smoke"]
        )
        self.assertEqual(entry_of(gh.issues[2])["findings"], [])

    def test_none_record_drops_the_label(self):
        gh, report = self.sort(
            [record(3, "Row: none — programme", labels=["row:smoke", "desk:hq"])]
        )
        self.assertEqual(report["#3"], "row-label-dropped")
        self.assertNotIn("row:smoke", gh.issues[3]["labels"])
        self.assertEqual(entry_of(gh.issues[3])["findings"], [])

    def test_multi_label_trims_to_the_record(self):
        gh, report = self.sort(
            [record(4, "Row (predicted): catalog",
                    labels=["row:smoke", "row:catalog", "desk:hq"])]
        )
        self.assertEqual(report["#4"], "row-labels-trimmed")
        self.assertEqual(
            gh.issues[4]["labels"], ["row:catalog", "desk:hq"]
        )
        self.assertEqual(entry_of(gh.issues[4])["findings"], [])

    def test_label_without_record_is_named_never_acted(self):
        gh, report = self.sort(
            [record(5, "No derivation stands yet.",
                    labels=["row:smoke", "desk:hq"])]
        )
        self.assertEqual(report["#5"], "named")
        self.assertEqual(gh.issues[5]["labels"], ["row:smoke", "desk:hq"])
        self.assertEqual(gh.adds, [])
        self.assertEqual(gh.removes, [])
        body = gh.posts[0][1]
        self.assertIn(
            "carries row:smoke but no derivation record stands", body
        )
        # The check's finding stands — it is a person's to cure.
        self.assertIn(
            "label-without-record",
            [f["kind"] for f in entry_of(gh.issues[5])["findings"]],
        )

    def test_undeclared_record_is_named_never_labelled(self):
        gh, report = self.sort(
            [record(6, "Row (predicted): mystery", labels=["desk:hq"])]
        )
        self.assertEqual(report["#6"], "named")
        self.assertFalse(
            any(l.startswith("row:") for l in gh.issues[6]["labels"])
        )
        self.assertIn("does not declare", gh.posts[0][1])

    def test_multi_label_without_record_is_named(self):
        gh, report = self.sort(
            [record(7, "Still deriving.",
                    labels=["row:smoke", "row:catalog", "desk:hq"])]
        )
        self.assertEqual(report["#7"], "named")
        self.assertIn("Named for a person", gh.posts[0][1])
        self.assertEqual(gh.removes, [])

    def test_template_suggestion_named_not_labelled(self):
        gh, report = self.sort(
            [record(8, "Filed from the template.",
                    labels=["benchmark", "desk:hq"])]
        )
        self.assertEqual(report["#8"], "named")
        self.assertIn("Suggested row: bench", gh.posts[0][1])
        self.assertNotIn("row:bench", gh.issues[8]["labels"])

    def test_ownership_suggestion_names_the_door(self):
        gh, _report = self.sort(
            [record(9, "see tools/smoke.py for the harness",
                    labels=["desk:hq"])]
        )
        body = gh.posts[0][1]
        self.assertIn("Suggested row: smoke", body)
        self.assertIn("its door: front", body)

    def test_doorless_ownership_names_itself_doorless(self):
        gh, _report = self.sort(
            [record(10, "tools/bench.py is slow", labels=["desk:hq"])]
        )
        self.assertIn("doorless", gh.posts[0][1])

    def test_organized_board_changes_nothing(self):
        issues = [
            record(11, "Row (predicted): smoke", labels=["row:smoke", "desk:pool"]),
            record(12, "Row: none — programme", labels=["desk:hq"]),
        ]
        gh, report = self.sort(issues)
        self.assertEqual(report, {"#11": "clean", "#12": "clean"})
        self.assertEqual(gh.posts, [])
        self.assertEqual(gh.adds, [])
        self.assertEqual(gh.removes, [])

    def test_second_pass_reads_the_firsts_board_quietly(self):
        issues = [
            record(1, "Row (predicted): smoke\n\nThe harness work."),
            record(5, "No derivation stands yet.",
                   labels=["row:smoke", "desk:hq"]),
        ]
        gh, _first = self.sort(issues)
        calls = (len(gh.posts), len(gh.adds), len(gh.removes))
        sorter = sort_mod.IssueSort(gh, CFG, tables())
        report = {f"#{n}": o for n, o in sorter.sweep()}
        self.assertEqual(
            (len(gh.posts), len(gh.adds), len(gh.removes)), calls
        )
        self.assertEqual(report["#1"], "sorted")
        self.assertEqual(report["#5"], "sorted")

    def test_dry_run_changes_nothing(self):
        issues = [record(1, "Row (predicted): smoke")]
        gh, report = self.sort(issues, dry_run=True)
        self.assertEqual(report["#1"], "row-labelled+desk-defaulted")
        self.assertEqual(gh.posts, [])
        self.assertEqual(gh.adds, [])
        self.assertEqual(gh.issues[1]["labels"], [])

    def test_unread_vocabulary_stands_the_row_acts_down(self):
        gh = FakeGh([record(1, "Row (predicted): smoke")])
        sorter = sort_mod.IssueSort(
            gh, CFG, sort_mod.Tables(None, {}, {}, set())
        )
        report = {f"#{n}": o for n, o in sorter.sweep()}
        self.assertEqual(gh.adds, [(1, "desk:pool")])
        self.assertEqual(report["#1"], "desk-defaulted")
        self.assertEqual(gh.removes, [])
        self.assertFalse(
            any(label.startswith("row:") for _n, label in gh.adds)
        )


class EventTests(unittest.TestCase):
    def sorter_for(self, issues):
        gh = FakeGh(issues)
        return gh, sort_mod.IssueSort(gh, CFG, tables())

    def test_issue_opened_is_sorted(self):
        gh, sorter = self.sorter_for([record(1, "Row (predicted): smoke")])
        event = {"action": "opened",
                 "issue": {"number": 1, "user": {"type": "User"}}}
        self.assertEqual(
            sorter.handle_event("issues", event)[1],
            "row-labelled+desk-defaulted",
        )

    def test_bot_comment_is_ignored(self):
        _gh, sorter = self.sorter_for([record(1, "Row (predicted): smoke")])
        event = {
            "action": "created",
            "comment": {"user": {"type": "Bot"}},
            "issue": {"number": 1, "user": {"type": "User"}},
        }
        self.assertEqual(
            sorter.handle_event("issue_comment", event)[1], "ignored (bot)"
        )

    def test_pull_request_comment_is_ignored(self):
        _gh, sorter = self.sorter_for([record(1, "Row (predicted): smoke")])
        event = {
            "action": "created",
            "comment": {"user": {"type": "User"}},
            "issue": {"number": 1, "pull_request": {},
                      "user": {"type": "User"}},
        }
        self.assertEqual(
            sorter.handle_event("issue_comment", event)[1],
            "ignored (pull request)",
        )

    def test_closed_issue_is_ignored(self):
        gh, sorter = self.sorter_for([record(1, "Row (predicted): smoke")])
        gh.issues[1]["state"] = "closed"
        event = {"action": "opened",
                 "issue": {"number": 1, "user": {"type": "User"}}}
        self.assertEqual(
            sorter.handle_event("issues", event)[1], "ignored (closed)"
        )

    def test_comment_carrying_a_record_sorts(self):
        gh, sorter = self.sorter_for(
            [record(1, "Filed bare.", labels=["desk:hq"],
                    comments=["Row (predicted): catalog"])]
        )
        event = {
            "action": "created",
            "comment": {"user": {"type": "User"}},
            "issue": {"number": 1, "user": {"type": "User"}},
        }
        self.assertEqual(
            sorter.handle_event("issue_comment", event)[1], "row-labelled"
        )
        self.assertIn("row:catalog", gh.issues[1]["labels"])


class RouterTests(unittest.TestCase):
    def board(self):
        return [
            record(11, "Row (predicted): smoke", labels=["desk:pool"]),
            record(12, "Row (predicted): catalog",
                   labels=["desk:pool", "needs:gpu"]),
            record(13, "Row: none — programme", labels=["desk:pool"]),
            record(14, "No record yet.", labels=["row:smoke", "desk:pool"]),
            record(15, "Row (predicted): bench",
                   labels=["blocked", "desk:hq"]),
            record(16, "Row (predicted): catalog",
                   labels=["row:smoke", "desk:hq"]),
        ]

    def router(self, issues):
        gh = FakeGh(issues)
        return gh, sort_mod.IssueRoute(gh, CFG, tables())

    def test_row_selection_reads_record_then_cache(self):
        _gh, router = self.router(self.board())
        members, named = router.select({"row": "smoke"})
        self.assertEqual([m["number"] for m in members], [11, 14])
        self.assertTrue(all(m["via"] == "row:smoke" for m in members))
        self.assertTrue(any("stale cache" in line for line in named))
        self.assertTrue(
            any("programme exception" in line for line in named)
        )

    def test_stale_cache_still_routes_by_its_record(self):
        _gh, router = self.router(self.board())
        members, named = router.select({"row": "catalog"})
        self.assertEqual([m["number"] for m in members], [12, 16])
        self.assertTrue(any("stale cache" in line for line in named))

    def test_state_selection_uses_the_consolidated_vocabulary(self):
        _gh, router = self.router(self.board())
        members, _named = router.select({"state": "buildable"})
        self.assertEqual(
            [m["number"] for m in members], [11, 12, 13, 14, 16]
        )
        members, _named = router.select({"state": "blocked"})
        self.assertEqual([m["number"] for m in members], [15])

    def test_programme_named_under_a_row_selection(self):
        _gh, router = self.router(self.board())
        members, named = router.select({"row": "smoke"})
        self.assertNotIn(13, [m["number"] for m in members])
        self.assertTrue(
            any("#13" in line and "programme" in line for line in named)
        )
        # Under no row selection the programme issue routes
        # on its other axes like any other — it is named an
        # exception only where a row is the basis.
        members, _named = router.select({})
        self.assertIn(13, [m["number"] for m in members])

    def test_door_selection_joins_through_the_routes(self):
        _gh, router = self.router(self.board())
        members, _named = router.select({"door": "front"})
        self.assertEqual([m["number"] for m in members], [11, 14])

    def test_needs_and_desk_selection(self):
        _gh, router = self.router(self.board())
        members, _named = router.select({"needs": "gpu"})
        self.assertEqual([m["number"] for m in members], [12])
        members, _named = router.select({"desk": "hq"})
        self.assertEqual([m["number"] for m in members], [15, 16])

    def test_dry_run_posts_nothing(self):
        gh, router = self.router(self.board())
        lines = []
        members, _named = router.route(
            {"row": "smoke"}, "hq", False, emit=lines.append
        )
        self.assertEqual([m["number"] for m in members], [11, 14])
        self.assertEqual(gh.posts, [])
        self.assertTrue(any("dry run" in line for line in lines))
        self.assertTrue(any("membership:" in line for line in lines))

    def test_execute_posts_route_and_moves_the_label(self):
        gh, router = self.router(self.board())
        members, _named = router.route(
            {"row": "smoke"}, "hq", True, emit=lambda _line: None
        )
        self.assertEqual([m["number"] for m in members], [11, 14])
        self.assertEqual([n for n, _b in gh.posts], [11, 14])
        self.assertIn("/route", gh.posts[0][1])
        self.assertIn(sort_mod.ROUTE_MARK, gh.posts[0][1])
        self.assertIn("desk:hq", gh.issues[11]["labels"])
        self.assertNotIn("desk:pool", gh.issues[11]["labels"])


class SettingsTests(unittest.TestCase):
    def test_empty_settings(self):
        self.assertEqual(
            sort_mod.parse_config(""),
            {"default_desk": "", "desks": [], "template_rows": {}},
        )

    def test_default_outside_the_desks_refuses(self):
        with self.assertRaises(ValueError):
            sort_mod.parse_config("default_desk: hq\ndesks: pool\n")

    def test_non_slug_template_row_refuses(self):
        with self.assertRaises(ValueError):
            sort_mod.parse_config("template_rows:\n  bug: Not A Slug\n")

    def test_derive_state_precedence(self):
        self.assertEqual(
            sort_mod.derive_state(["claimed", "blocked"]), "blocked"
        )
        self.assertEqual(sort_mod.derive_state(["claimed"]), "claimed")
        self.assertEqual(sort_mod.derive_state([]), "buildable")

    def test_derive_state_posture_labels(self):
        # The posture family (issues #1603, #1607):
        # commissioned-form work derives as its own
        # state, never as build work awaiting a seat;
        # a wait or a standing claim still outranks it.
        self.assertEqual(sort_mod.derive_state(["audit"]), "audit")
        self.assertEqual(sort_mod.derive_state(["blind"]), "blind")
        self.assertEqual(
            sort_mod.derive_state(["audit", "claimed"]), "claimed"
        )
        self.assertEqual(
            sort_mod.derive_state(["blind", "blocked"]), "blocked"
        )


class HandlerTests(unittest.TestCase):
    def run_handler(self, handler, name, args, env, gh=None):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(registry.get("status", name), args, out, registry)
        with mock.patch.dict(os.environ, env, clear=True):
            if gh is not None:
                with mock.patch.object(
                    sort_mod, "Gh", lambda repo, token, api=None: gh
                ):
                    status, fields = handler(ctx)
            else:
                status, fields = handler(ctx)
        return status, fields, out.buffered

    def test_sort_no_repo_refuses(self):
        args = SimpleNamespace(repo="", root="", dry_run=False)
        status, fields, lines = self.run_handler(
            sort_mod.issue_sort, "issue-sort", args, {}
        )
        self.assertEqual((status, fields["error"]), ("FAIL", "no-repo"))
        self.assertTrue(any("Nothing was sorted" in line for line in lines))

    def test_sort_no_token_refuses(self):
        args = SimpleNamespace(repo="owner/repo", root="", dry_run=False)
        status, fields, _lines = self.run_handler(
            sort_mod.issue_sort, "issue-sort", args, {}
        )
        self.assertEqual((status, fields["error"]), ("FAIL", "no-token"))

    def test_bad_settings_file_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / ".github" / "issue-sort.yml"
            config.parent.mkdir(parents=True)
            config.write_text("default_desk: hq\ndesks: pool\n")
            args = SimpleNamespace(repo="owner/repo", root=tmp, dry_run=False)
            status, fields, lines = self.run_handler(
                sort_mod.issue_sort, "issue-sort", args,
                {"GITHUB_TOKEN": "t"},
            )
            self.assertEqual(
                (status, fields["error"]), ("FAIL", "bad-config")
            )
            self.assertTrue(
                any("is not one of the declared desks" in line for line in lines)
            )

    def test_sort_handler_sorts_through_the_fake(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / ".github" / "issue-sort.yml"
            config.parent.mkdir(parents=True)
            config.write_text(
                "default_desk: pool\ndesks: hq, pool\n"
            )
            gh = FakeGh(
                [record(1, "Row (predicted): smoke")],
                files={
                    "design/code-map.md": CODEMAP,
                    "design/routes.yaml": ROUTES,
                },
            )
            args = SimpleNamespace(repo="owner/repo", root=tmp, dry_run=False)
            status, fields, lines = self.run_handler(
                sort_mod.issue_sort, "issue-sort", args,
                {"GITHUB_TOKEN": "t"}, gh=gh,
            )
            self.assertEqual(status, "PASS")
            self.assertEqual(fields["acted"], 1)
            self.assertTrue(
                any(
                    line.startswith("#1: row-labelled+desk-defaulted")
                    for line in lines
                )
            )
            self.assertIn("row:smoke", gh.issues[1]["labels"])

    def test_route_refusals(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / ".github" / "issue-sort.yml"
            config.parent.mkdir(parents=True)
            config.write_text("desks: hq, pool\n")
            base = dict(
                repo="owner/repo", root=tmp, row="", door="", state="",
                desk="", needs="", to_desk="", execute=False,
            )
            status, fields, _ = self.run_handler(
                sort_mod.issue_route, "issue-route",
                SimpleNamespace(**base), {"GITHUB_TOKEN": "t"},
            )
            self.assertEqual(fields["error"], "no-destination")
            base["to_desk"] = "hq"
            status, fields, _ = self.run_handler(
                sort_mod.issue_route, "issue-route",
                SimpleNamespace(**base), {"GITHUB_TOKEN": "t"},
            )
            self.assertEqual(fields["error"], "no-selection")
            base["state"] = "sideways"
            status, fields, _ = self.run_handler(
                sort_mod.issue_route, "issue-route",
                SimpleNamespace(**base), {"GITHUB_TOKEN": "t"},
            )
            self.assertEqual(fields["error"], "unknown-state")
            base["state"] = ""
            base["to_desk"] = "cellar"
            status, fields, _ = self.run_handler(
                sort_mod.issue_route, "issue-route",
                SimpleNamespace(**base), {"GITHUB_TOKEN": "t"},
            )
            self.assertEqual(fields["error"], "unknown-desk")


class RegistrationTests(unittest.TestCase):
    def test_all_three_commands_register_as_writes(self):
        registry = Registry()
        definitions.register(registry)
        sort_cmd = registry.get("status", "issue-sort")
        event = registry.get("status", "issue-event")
        route = registry.get("status", "issue-route")
        self.assertEqual(mcp.ACCESS["status issue-sort"], "write")
        self.assertEqual(mcp.ACCESS["status issue-event"], "write")
        self.assertEqual(mcp.ACCESS["status issue-route"], "write")


if __name__ == "__main__":
    unittest.main()
