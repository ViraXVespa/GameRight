from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread  # noqa: E402


class DomainReadPostgres_part2:
    def test_the_page_state_reads_whole_in_one_request(self):
        # The one /state answer since Step 6e
        # (GR #2993): read_page_state reads the
        # page's bindings live at the asking — no
        # refresh prepares them and no composed
        # document stands — so the fixtures stand in
        # the answer as they stand, in one request.
        page = domainread.read_page_state(self.db)
        state = page["state"]
        self.assertEqual(
            set(state),
            {"workers", "issues", "pull_requests",
             "flag_stops", "triggers", "queue",
             "work_records", "conditions", "condition_kinds",
             "corrections", "correction_kinds", "figures",
             "flow", "enrolments", "surface_activity",
             "extents"},
        )
        # The generation is the layer's latest
        # movement moment, carried as text.
        generation = page["presentation"]["generation"]
        self.assertIsInstance(generation, str)
        self.assertEqual(
            generation, domainread.read_generation(self.db))
        # The chains member stands in its panel
        # (GR #2575); the fixtures author no chain,
        # so the panel carries the empty array over
        # them.
        self.assertEqual(domainread.read_panel(self.db, "chains"), [])
        grouping = domainread.read_panel(self.db, "groupings")[0]
        self.assertEqual(grouping["number"], 1950)
        self.assertTrue(grouping["ready"])
        self.assertEqual(grouping["members"], 1)
        self.assertEqual(grouping["open_members"], 1)
        self.assertEqual(grouping["claimed_members"], 0)
        worker = next(
            w for w in domainread.read_panel(self.db, "workers")
            if w["id"] == self.seat)
        self.assertEqual(worker["desk_name"], "GameRight")
        self.assertEqual(worker["desk_id"], self.desk)
        scene = next(w for w in state["workers"] if w["id"] == self.seat)
        self.assertEqual(scene["desk_name"], "GameRight")
        issue = next(
            i for i in domainread.read_panel(self.db, "issues")
            if i["id"] == self.issue)
        self.assertFalse(issue["is_claimed"])
        self.assertTrue(issue["can_claim"])
        self.assertEqual(issue["labels"], ["priority:high", "task:signal"])
        # The figures binding carries its view's row
        # list, in the view's own shape.
        self.assertEqual(
            state["figures"], [{"flag": "facepalm", "hits": 2}])
        relations = domainread.read_panel(self.db, "relations")
        self.assertEqual(relations[0]["name"], "GameRight")
        self.assertEqual(state["triggers"][0]["failed_fires"], 1)
        self.assertTrue(state["flag_stops"][0]["open"])
        self.assertEqual(len(state["queue"]), 1)
        worktrees = domainread.read_panel(self.db, "worktree_entries")
        self.assertEqual(len(worktrees), 1)
        # The extent states the standing classes once
        # (GR #3016): the fixture's seat stands under
        # an open flag stop, so the working class is
        # empty and the seat counts as stopped, the
        # desk as a desk — not the row count whole.
        self.assertEqual(
            state["extents"],
            {"workers": 0, "desks": 1, "stopped": 1})
        # The finished Job stands in the panel with
        # the item in the repository's own naming;
        # the open Job on the issue stands nowhere in
        # the panel.
        records = domainread.read_panel(self.db, "work_records")
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["worker_name"], "gr-1767-read-seat")
        self.assertEqual(record["repo_owner"], "ViraXVespa")
        self.assertEqual(record["repo_name"], "GameRight")
        self.assertEqual(record["number"], 1771)
        self.assertEqual(record["title"], "The read layer")
        self.assertEqual(record["desk"], "GameRight")
        self.assertEqual(record["door"], "signal.page")
        self.assertEqual(record["outcome"], "finished")
        self.assertEqual(record["proof"], "PR #1770")
        self.assertEqual(len(state["work_records"]), 1)
        self.assertEqual(state["work_records"][0]["number"], 1771)

    def test_per_panel_views_read_alone(self):
        for view in (
            "standing_workers", "standing_issues", "standing_pull_requests",
            "standing_triggers", "standing_flag_stops",
            "standing_work_records",
            "standing_resource_entries", "standing_worktree_entries",
            "standing_figures", "standing_relations",
        ):
            rows = self.db.execute(f"SELECT * FROM {view}").fetchall()
            self.assertTrue(rows, f"{view} read empty over the fixtures")
