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
from test_roadmap_derivation import DERIVE_SOURCE, derive_gh
from roadmapkit import README, TreeCase


class DerivationSurfaceTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", DERIVE_SOURCE)
        self.write("README.md", README)

    def run_action(self, action, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap(action, **opts)

    def test_render_carries_derived_state(self):
        found = self.run_action("render", derive_gh())
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any("state derived live from GitHub issues" in ln
                and "landed-piece" in ln and "open-piece" in ln
                for ln in found.lines),
            found.lines,
        )
        doc = (self.root / "ROADMAP.md").read_text(encoding="utf-8")
        completed = doc.split("## Completed", 1)[1]
        self.assertIn("**Landed piece**", completed)
        self.assertNotIn("**Open piece**", completed)
        remains = doc.split("## What remains", 1)[1].split("## Completed")[0]
        self.assertIn("**Open piece**", remains)
        self.assertIn("**Half piece**", remains)

    def test_list_derives_and_names_the_changes(self):
        found = self.run_action("list", derive_gh())
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("M1 — Core: 1 of 4 done (In Progress)", text)
        self.assertIn(
            "open: half-piece — Half piece (in-progress) — #12, 13", text
        )
        self.assertIn(
            "open: open-piece — Open piece (planned) — #14", text
        )
        self.assertNotIn("open: landed-piece", text)
        self.assertIn(
            "state derived live from GitHub issues: 3 item(s) differ "
            "from the source's stored status "
            "(landed-piece, half-piece, open-piece)",
            text,
        )
        # The stored source is untouched by a read: derivation is
        # computed at generation, never written back.
        self.assertEqual(
            parse_roadmap(self.source_text())
            .item_by_id("landed-piece").status,
            "planned",
        )

    def test_check_passes_on_derived_artefacts(self):
        self.run_action("render", derive_gh())
        found = self.run_action("check", derive_gh())
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any("state derived live" in ln for ln in found.lines),
            found.lines,
        )
        self.assertEqual(found.fields["done"], 1)
        self.assertEqual(found.fields["items"], 4)

    def test_check_passes_on_stored_state_artefacts_with_notes(self):
        # Render with the board unreachable: the artefacts carry
        # the stored fallback (open-piece done, landed-piece open).
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            rendered = self.roadmap("render", repo="Owner/Repo")
        self.assertEqual(rendered.status, "PASS")
        self.assertTrue(
            any("UNMEASURED" in ln for ln in rendered.lines),
            rendered.lines,
        )
        # Check with the board live: the artefacts disagree with
        # the DERIVED state. Since #733 that is a regeneration
        # note on the live judge's basis, not a failure — the
        # surfaces agree with the source as stored, so even the
        # landing regeneration leaves them standing; the lag is
        # the stored statuses'.
        found = self.run_action("check", derive_gh())
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any(
                "ROADMAP.md is behind the board's derived state" in ln
                for ln in found.lines
            ),
            found.lines,
        )
        self.assertTrue(
            any("no hand-render is owed" in ln for ln in found.lines),
            found.lines,
        )

    def test_check_names_board_movement_as_the_note_cause(self):
        # #563, re-grounded by #733: artefacts rendered from
        # the source as stored, then the board moves (here it
        # simply becomes readable, with states the stored
        # fallback disagrees with). The surfaces still agree
        # with the source as stored, so the regeneration note
        # names the board as the cause — the branch did
        # nothing wrong, and no merge or re-render is
        # prescribed: the note names the stored statuses as
        # the lag and the sync bridge as its remedy.
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            self.roadmap("render", repo="Owner/Repo")
        found = self.run_action("check", derive_gh())
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn(
            "ROADMAP.md is behind the board's derived state",
            joined,
        )
        self.assertIn("the board moved since the render", joined)
        self.assertIn("the lag is the stored statuses'", joined)
        self.assertIn("render --sync-stored", joined)
        self.assertNotIn("merge the base branch in", joined)
        self.assertNotIn("rebase", joined)
        self.assertNotIn("this change's own source edits", joined)

    def test_check_names_own_source_change_as_the_note_cause(self):
        # #563, re-grounded by #733: render live, then the
        # branch's own source moves (an item's title — carried
        # by the source under both the stored and the derived
        # render). The surfaces now disagree with the source
        # itself, so the regeneration note names the change
        # as the cause — and the landing regeneration, not
        # this change, refreshes them.
        self.run_action("render", derive_gh())
        self.write(
            "design/roadmap.yaml",
            DERIVE_SOURCE.replace(
                "title: Open piece", "title: Open piece renamed"
            ),
        )
        found = self.run_action("check", derive_gh())
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn(
            "ROADMAP.md is behind the source as stored — "
            "this change's own source edits left it behind",
            joined,
        )
        self.assertIn("the landing regeneration", joined)
        self.assertNotIn("behind the board's derived state", joined)

    def test_check_offline_note_names_no_cause(self):
        # #563, re-grounded by #733: with the board unreadable
        # the two causes cannot be told apart, so the
        # regeneration note stays plain and states its
        # basis — source-state, UNMEASURED against the board.
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            self.roadmap("render", repo="Owner/Repo")
            doc_path = self.root / "ROADMAP.md"
            doc_path.write_text(
                doc_path.read_text(encoding="utf-8") + "hand edit\n",
                encoding="utf-8",
            )
            found = self.roadmap("check", repo="Owner/Repo")
        self.assertEqual(found.status, "INFO")
        joined = "\n".join(found.lines)
        self.assertIn(
            "ROADMAP.md is behind the source as stored "
            "(source-state, UNMEASURED against the board)",
            joined,
        )
        self.assertNotIn("the board moved since the render", joined)
        self.assertNotIn("this change's own source edits", joined)
        self.assertIn("state NOT derived", joined)
        self.assertIn("UNMEASURED against the board", joined)

    def test_gh_unavailable_degrades_check_to_info(self):
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            self.roadmap("render", repo="Owner/Repo")
            found = self.roadmap("check", repo="Owner/Repo")
        self.assertEqual(found.status, "INFO")
        joined = "\n".join(found.lines)
        self.assertIn("roadmap ok:", joined)
        self.assertIn("state NOT derived", joined)
        self.assertIn("not on PATH", joined)
        self.assertIn("UNMEASURED", joined)

    def test_unreadable_cited_issue_degrades_the_whole_derivation(self):
        gh = derive_gh()
        del gh.views[14]  # open-piece's issue does not answer
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            self.roadmap("render", repo="Owner/Repo")
        found = self.run_action("check", gh)
        self.assertEqual(found.status, "INFO")
        joined = "\n".join(found.lines)
        self.assertIn("state NOT derived", joined)
        self.assertIn("item open-piece (issue 14)", joined)
        self.assertIn("could not be read", joined)
