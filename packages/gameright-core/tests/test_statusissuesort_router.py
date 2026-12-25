from statusissuesortkit import *  # noqa: F401,F403
import unittest
from gameright.core import statusissuesort as sort_mod
from statusissuesortkit import CFG, FakeGh, record, tables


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
