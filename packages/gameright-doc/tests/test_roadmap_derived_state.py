from roadmapkit import *  # noqa: F401,F403
from unittest import mock
from gameright.core import found as found_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc.roadmap import (
    badge_text,
    build_roadmap,
    milestone_state,
    parse_roadmap,
    readme_block,
    roadmap_doc,
    roadmap_problems,
    Item,
    _Refused,
)
from test_roadmap_ahead import AHEAD_SOURCE, DERIVED_SOURCE, ahead_gh
from roadmapkit import FakeGh, README, TreeCase, gh_issue


class DerivedStateTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", AHEAD_SOURCE)
        self.write("README.md", README)

    def run_action(self, action, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap(action, **opts)

    def stored(self, iid):
        return parse_roadmap(self.source_text()).item_by_id(iid)

    def test_list_honors_the_derived_state(self):
        found = self.run_action("list", ahead_gh())
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        # The stated item carries its stored state; its
        # unmarked twin derives planned from the same board.
        self.assertIn(
            "open: programme-piece — Programme piece "
            "(in-progress) — #21",
            text,
        )
        self.assertIn(
            "open: twin-piece — Twin piece (planned) — #22", text
        )
        # Done over an open issue is not the mark's to settle:
        # done-piece derives planned like any cited item.
        self.assertIn(
            "open: done-piece — Done piece (planned) — #23", text
        )
        self.assertIn(
            "state derived live from GitHub issues: 3 item(s) "
            "differ from the source's stored status "
            "(twin-piece, done-piece, caught-piece); 1 item(s) "
            "stand ahead of the board's derivation on their "
            "`ahead:` stated evidence (programme-piece)",
            text,
        )
        # A read never writes: the source stands as stored.
        self.assertEqual(self.stored("programme-piece").status,
                         "in-progress")
        self.assertEqual(self.stored("twin-piece").status,
                         "in-progress")

    def test_check_passes_both_modes_with_the_derived_states_printed(self):
        self.write("design/roadmap.yaml", DERIVED_SOURCE)
        rendered = self.run_action("render", ahead_gh())
        self.assertEqual(rendered.status, "PASS")
        joined = "\n".join(rendered.lines)
        self.assertIn(
            "this render carries 1 stated state(s) "
            "standing ahead of the board",
            joined,
        )
        self.assertIn(
            "- item programme-piece: stored 'in-progress' "
            "stands ahead of the board's derived 'planned' on "
            "its stated evidence: two of the three batches stand "
            "landed; the issue closes when the last batch lands",
            joined,
        )
        doc = (self.root / "ROADMAP.md").read_text(encoding="utf-8")
        remains = doc.split("## What remains", 1)[1]
        self.assertIn("**Programme piece**", remains)
        # The live judge: PASS, the stated evidence printed, the
        # item counted as started (not done, not planned).
        found = self.run_action(
            "check", FakeGh(
                labelled={"milestone:M1": []},
                views={21: gh_issue(21, "OPEN", [], "Programme")},
            )
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["problems"], 0)
        self.assertEqual(found.fields["derived"], 1)
        self.assertEqual(found.fields["done"], 0)
        joined = "\n".join(found.lines)
        self.assertIn(
            "1 stated state(s) stand ahead of the board "
            "on their stated evidence (standing, named, not a "
            "defect):",
            joined,
        )
        self.assertIn(
            "- item programme-piece: stored 'in-progress' "
            "stands ahead of the board's derived 'planned'",
            joined,
        )
        # The board-blind judge (CI's): the surfaces carry the
        # stored status the derivation honors, so nothing is
        # behind on its basis either — zero problems, the
        # standing INFO of an unmeasured derivation.
        with mock.patch.object(board_read_mod, "_gh_on_path",
                               lambda: False):
            offline = self.roadmap("check", repo="Owner/Repo")
        self.assertEqual(offline.status, "INFO")
        self.assertEqual(offline.fields["problems"], 0)
        self.assertFalse(
            any("is behind" in ln for ln in offline.lines),
            offline.lines,
        )

    def test_sync_stored_never_moves_a_derived_state(self):
        found = self.run_action(
            "render", ahead_gh(), sync_stored=True
        )
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        # The unmarked divergences sync as always...
        self.assertIn(
            "- item twin-piece: status in-progress -> planned",
            joined,
        )
        self.assertIn(
            "- item done-piece: status done -> planned", joined
        )
        self.assertIn(
            "- item caught-piece: status in-progress -> done",
            joined,
        )
        # ...the stated item is not among them, and its
        # mark and stored status both stand afterwards.
        self.assertNotIn("- item programme-piece: status", joined)
        self.assertEqual(self.stored("programme-piece").status,
                         "in-progress")
        self.assertIn(
            "two of the three batches",
            self.stored("programme-piece").ahead,
        )
        self.assertEqual(self.stored("twin-piece").status, "planned")
        self.assertEqual(self.stored("done-piece").status, "planned")
        self.assertEqual(self.stored("caught-piece").status, "done")

    def test_show_prints_the_stated_evidence(self):
        shown = self.run_action("show", ahead_gh(),
                                id="programme-piece")
        self.assertEqual(shown.status, "PASS")
        self.assertTrue(
            any(ln.startswith("ahead: two of the three batches")
                for ln in shown.lines),
            shown.lines,
        )

    def test_set_and_add_carry_the_mark(self):
        set_found = self.roadmap(
            "set", id="twin-piece",
            ahead="the twin's evidence, named late",
        )
        self.assertEqual(set_found.status, "PASS")
        self.assertEqual(
            self.stored("twin-piece").ahead,
            "the twin's evidence, named late",
        )
        cleared = self.roadmap("set", id="twin-piece", ahead="")
        self.assertEqual(cleared.status, "PASS")
        self.assertEqual(self.stored("twin-piece").ahead, "")
        added = self.roadmap(
            "add", id="late-piece", title="Late piece",
            milestone="M1", issue="31",
            ahead="named at adoption",
        )
        self.assertEqual(added.status, "PASS")
        self.assertEqual(
            self.stored("late-piece").ahead, "named at adoption"
        )
