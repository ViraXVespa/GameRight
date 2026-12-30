from diagnosekit import *  # noqa: F401,F403
from diagnosekit import DiagnoseCase


class DiagnoseTests(DiagnoseCase):
    def test_clean_tree_passes_under_both_judges(self):
        # Render live, stored statuses brought along: both pass.
        self.run_board("render", sync_stored=True)
        before = self.tree_bytes()
        found = self.run_board("diagnose")
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn("diagnosis: no problems and no divergence", joined)
        self.assertIn("board: read live from GitHub issues", joined)
        self.assertIn("the board-reading judge stands PASS (0", joined)
        self.assertIn("the board-blind judge stands INFO (0", joined)
        self.assertEqual(found.fields["problems"], 0)
        self.assertEqual(found.fields["divergence"], 0)
        # Read-only: not a byte moved.
        self.assertEqual(self.tree_bytes(), before)

    def test_divergence_is_the_diagnosis_when_local_check_is_green(self):
        # The treadmill case: local green — and since #733 the
        # board-blind judge no longer fails the surfaces
        # either; the one failure left is the divergence
        # itself, stored statuses the board has moved past.
        self.run_board("render")
        found = self.run_board("diagnose")
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("stored-vs-derived divergence", joined)
        self.assertIn(
            "- item landed-piece: stored 'planned' -> derived 'done'",
            joined,
        )
        self.assertIn(
            "- item open-piece: stored 'done' -> derived 'planned'",
            joined,
        )
        self.assertIn("render --sync-stored", joined)
        self.assertIn("the board-reading judge stands PASS (0", joined)
        self.assertIn(
            "the board-blind judge stands INFO "
            "(0 problem(s), 1 surface(s) awaiting regeneration)",
            joined,
        )
        self.assertEqual(found.fields["divergence"], 3)
        self.assertEqual(found.fields["problems"], 0)

    def test_fix_closes_the_divergence_and_both_judges_pass(self):
        self.run_board("render")
        found = self.run_board("diagnose", fix=True)
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn(
            "fix: applied `gameright doc roadmap render "
            "--sync-stored`",
            joined,
        )
        self.assertIn("after the fix:", joined)
        self.assertIn("diagnosis: no problems and no divergence", joined)
        self.assertEqual(self.stored_status("landed-piece"), "done")
        self.assertEqual(self.stored_status("open-piece"), "planned")
        # The proof is the pair, re-run under both judges.
        # The check itself sits on the tree alone (#2843): the
        # offline run is the check — its ground is the tree,
        # so its verdict is whole where the board-blind judge
        # inside diagnose still stands INFO.
        self.assertEqual(self.run_board("check").status, "PASS")
        self.assertEqual(self.run_offline("check").status, "PASS")

    def test_board_movement_is_the_divergence_and_fix_bridges_it(self):
        # Surfaces rendered as stored; the board has since
        # moved. Under #733 the picture is the divergence —
        # stored statuses the board has moved past, the
        # surfaces current on the stored basis and behind only
        # on the derived one — and --fix applies the sync
        # bridge. The #726 stand-down (a git act this command
        # does not perform) is abolished with the tax it fed.
        self.run_offline("render")
        found = self.run_board("diagnose", fix=True)
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn(
            "ROADMAP.md: behind the board's derived state only",
            joined,
        )
        self.assertIn(
            "fix: applied `gameright doc roadmap render "
            "--sync-stored`",
            joined,
        )
        self.assertNotIn("a git act this command does not perform", joined)
        self.assertNotIn("merge the base branch in", joined)
        # The bridge landed: the stored statuses moved.
        self.assertEqual(self.stored_status("landed-piece"), "done")

    def test_own_change_names_its_cause_and_fix_renders(self):
        self.run_board("render", sync_stored=True)
        # The branch's own source moves (a title, carried under
        # both renders): the change itself is the stale cause.
        source = (self.root / "design/roadmap.yaml").read_text(
            encoding="utf-8"
        )
        self.write(
            "design/roadmap.yaml",
            source.replace(
                "title: Open piece", "title: Open piece renamed"
            ),
        )
        found = self.run_board("diagnose")
        # A surface behind the source is a regeneration note,
        # not a failure (#733); the note names the cause.
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn(
            "ROADMAP.md: behind the source as stored — "
            "this change's own source edits left it behind",
            joined,
        )
        self.assertIn("remedy (regeneration)", joined)
        self.assertNotIn("behind the board's derived state only", joined)
        fixed = self.run_board("diagnose", fix=True)
        self.assertEqual(fixed.status, "PASS")
        self.assertIn(
            "fix: applied `gameright doc roadmap render`",
            "\n".join(fixed.lines),
        )

    def test_offline_diagnosis_names_no_cause(self):
        # Board unreadable: causes stay indeterminate and the
        # state UNMEASURED — never a fabricated cause. A
        # surface behind the stored source is a regeneration
        # note, so the diagnosis stands INFO, not FAIL (#733).
        self.run_offline("render")
        self.stale_the_doc()
        found = self.run_offline("diagnose")
        self.assertEqual(found.status, "INFO")
        joined = "\n".join(found.lines)
        self.assertIn("board: NOT read", joined)
        self.assertIn("UNMEASURED against the board", joined)
        self.assertIn("- ROADMAP.md: behind the source as stored", joined)
        self.assertNotIn("behind the board's derived state only", joined)
        self.assertNotIn("this change's own source edits", joined)
        self.assertIn("only the board-blind judge could sit", joined)

    def test_offline_clean_tree_is_info_not_pass(self):
        self.run_offline("render")
        found = self.run_offline("diagnose")
        self.assertEqual(found.status, "INFO")
        joined = "\n".join(found.lines)
        self.assertIn(
            "no problems and no divergence under the board-blind judge",
            joined,
        )
        self.assertIn("UNMEASURED", joined)

    def test_offline_fix_renders_against_the_stored_state(self):
        self.run_offline("render")
        self.stale_the_doc()
        found = self.run_offline("diagnose", fix=True)
        self.assertEqual(found.status, "INFO")
        joined = "\n".join(found.lines)
        self.assertIn(
            "fix: applied `gameright doc roadmap render`", joined
        )
        self.assertIn("after the fix:", joined)
