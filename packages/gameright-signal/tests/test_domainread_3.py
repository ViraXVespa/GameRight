from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread  # noqa: E402


class DomainReadPostgres_part2:
    def test_standing_state_reads_whole_in_one_request(self):
        # The composition stands on the prepared
        # panels (GR #2551): the view aggregates the
        # panels' stored rows, so the fixtures stand
        # in it once a refresh has prepared them —
        # the whole refresh here, the fixtures' cycle.
        refresher = self._refresher()
        domainread.refresh_presentation(refresher.db)
        rows = self.db.execute("SELECT panel, state FROM standing_state").fetchall()
        self.assertEqual(len(rows), 1)
        state = rows[0][1]
        self.assertEqual(
            set(state),
            {"workers", "issues", "groupings", "chains", "doors",
             "pull_requests", "triggers",
             "flag_stops", "work_records", "resources", "figures",
             "relations", "conditions", "corrections",
             "relay_entries", "wake_entries", "surface_observations"},
        )
        # The chains member stands in the document
        # (GR #2575); the fixtures author no chain,
        # so it carries the empty array over them.
        self.assertEqual(state["chains"], [])
        grouping = state["groupings"][0]
        self.assertEqual(grouping["number"], 1950)
        self.assertTrue(grouping["ready"])
        self.assertEqual(grouping["members"], 1)
        self.assertEqual(grouping["open_members"], 1)
        self.assertEqual(grouping["claimed_members"], 0)
        worker = next(w for w in state["workers"] if w["id"] == self.seat)
        self.assertEqual(worker["desk_name"], "GameRight")
        self.assertEqual(worker["desk_id"], self.desk)
        issue = state["issues"][0]
        self.assertFalse(issue["is_claimed"])
        self.assertTrue(issue["can_claim"])
        self.assertEqual(issue["labels"], ["priority:high", "task:signal"])
        self.assertEqual(state["figures"], {"facepalm": 2})
        self.assertEqual(state["relations"][0]["name"], "GameRight")
        self.assertEqual(state["triggers"][0]["failed_fires"], 1)
        self.assertTrue(state["flag_stops"][0]["open"])
        self.assertEqual(len(state["resources"]["queue"]), 1)
        self.assertEqual(len(state["resources"]["worktrees"]), 1)
        # The finished Job stands in the document with the
        # item in the repository's own naming; the open
        # Job on the issue stands nowhere in the panel.
        records = state["work_records"]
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
