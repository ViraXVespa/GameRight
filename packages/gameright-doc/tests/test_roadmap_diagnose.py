"""`gameright doc roadmap diagnose` (issue #726): the
staleness protocol the retired read-roadmap-staleness skill
carried as prose, performed as machinery — the check under
both judges, each surface's freshness stated on the
sitting judge's own basis, its cause named, its remedy, and
the stored-vs-derived divergence with its sync remedy.
Since #733 a surface behind its source is a regeneration
note, never a failure; the divergence and authored
problems are what fail. Fixtures: a cited source and a
fixture board on the `_gh` seam — no network."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import gameright.core.found as found_mod
import gameright.doc.roadmap as roadmap_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc.roadmap import build_roadmap

README = "# Demo\n\n<!-- roadmap:begin -->\n<!-- roadmap:end -->\n"

DERIVE_SOURCE = """\
milestones:
  M1: Core

items:
  - id: landed-piece
    title: Landed piece
    milestone: M1
    issue: 11
    status: planned
  - id: half-piece
    title: Half piece
    milestone: M1
    issue: 12, 13
    status: planned
  - id: open-piece
    title: Open piece
    milestone: M1
    issue: 14
    status: done
  - id: hand-piece
    title: Hand piece
    milestone: M1
    manual: kept by hand
    status: in-progress
"""


def gh_issue(number, state="OPEN", labels=(), title=""):
    return {
        "number": number, "state": state, "title": title,
        "labels": [{"name": name} for name in labels],
    }


class FakeGh:
    """Fixture `gh`: label reads answer per milestone label,
    views per issue number (a missing view answers None)."""

    def __init__(self, labelled=None, views=None):
        self.labelled = labelled or {}
        self.views = views or {}

    def __call__(self, *args):
        if args[:2] == ("api", "graphql"):
            # The composed scoped read (issue #1717) does not
            # answer through this fixture: the standing read
            # serves, as it does whenever the scoped form
            # cannot stand.
            return None
        if args[:2] == ("issue", "list"):
            label = args[args.index("--label") + 1]
            return json.dumps(self.labelled.get(label, []))
        if args[:2] == ("issue", "view"):
            rec = self.views.get(int(args[2]))
            return json.dumps(rec) if rec is not None else None
        raise AssertionError(f"unexpected gh call: {args}")


def derive_gh():
    """DERIVE_SOURCE's board: #11 closed, #12 closed + #13
    open, #14 open — three stored statuses diverge from it."""
    return FakeGh(
        labelled={"milestone:M1": []},
        views={
            11: gh_issue(11, "CLOSED", [], "Landed"),
            12: gh_issue(12, "CLOSED", [], "Half A"),
            13: gh_issue(13, "OPEN", [], "Half B"),
            14: gh_issue(14, "OPEN", [], "Open"),
        },
    )


class DiagnoseCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.write("design/roadmap.yaml", DERIVE_SOURCE)
        self.write("README.md", README)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def roadmap(self, action, **opts):
        return build_roadmap(self.root, action, opts)

    def run_board(self, action, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(
            found_mod, "_gh", derive_gh()
        ), mock.patch.object(board_read_mod, "_gh_on_path", lambda: True):
            return self.roadmap(action, **opts)

    def run_offline(self, action, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            return self.roadmap(action, **opts)

    def tree_bytes(self):
        return {
            str(p.relative_to(self.root)): p.read_bytes()
            for p in sorted(self.root.rglob("*"))
            if p.is_file()
        }

    def stale_the_doc(self):
        doc_path = self.root / "ROADMAP.md"
        doc_path.write_text(
            doc_path.read_text(encoding="utf-8") + "hand edit\n",
            encoding="utf-8",
        )

    def stored_status(self, item_id):
        from gameright.doc.roadmap import parse_roadmap
        text = (self.root / "design/roadmap.yaml").read_text("utf-8")
        return parse_roadmap(text).item_by_id(item_id).status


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
        self.assertEqual(self.run_board("check").status, "PASS")
        self.assertEqual(self.run_offline("check").status, "INFO")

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


# #757: the disagreement report names two classes distinctly —
# the board-moved divergence (a lag, the sync bridge its
# remedy, the diagnosis's one freshness-side failure) and the
# stated divergence (a standing lead on named evidence,
# never a verdict input).
AHEAD_SOURCE = """\
milestones:
  M1: Core

items:
  - id: programme-piece
    title: Programme piece
    milestone: M1
    issue: 21
    ahead: >-
      two of the three batches stand landed; the issue
      closes when the last batch lands
    status: in-progress
  - id: twin-piece
    title: Twin piece
    milestone: M1
    issue: 22
    status: in-progress
"""

DERIVED_ONLY_SOURCE = """\
milestones:
  M1: Core

items:
  - id: programme-piece
    title: Programme piece
    milestone: M1
    issue: 21
    ahead: >-
      two of the three batches stand landed; the issue
      closes when the last batch lands
    status: in-progress
"""


def ahead_gh():
    """AHEAD_SOURCE's board: both issues open — the
    stated item stands ahead on its mark, the unmarked
    twin diverges the board-moved way."""
    return FakeGh(
        labelled={"milestone:M1": []},
        views={
            21: gh_issue(21, "OPEN", [], "Programme"),
            22: gh_issue(22, "OPEN", [], "Twin"),
        },
    )


class DerivedDiagnoseTests(DiagnoseCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", AHEAD_SOURCE)

    def run_board(self, action, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(
            found_mod, "_gh", ahead_gh()
        ), mock.patch.object(board_read_mod, "_gh_on_path", lambda: True):
            return self.roadmap(action, **opts)

    def test_the_two_classes_are_named_distinctly(self):
        self.run_board("render")
        found = self.run_board("diagnose")
        # The unmarked twin's divergence still fails the
        # diagnosis, in the board-moved class's own words.
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["divergence"], 1)
        self.assertEqual(found.fields["derived"], 1)
        self.assertEqual(found.fields["problems"], 0)
        joined = "\n".join(found.lines)
        self.assertIn(
            "stored-vs-derived divergence — 1 item(s) store "
            "a status the board has moved past:",
            joined,
        )
        self.assertIn(
            "- item twin-piece: stored 'in-progress' -> "
            "derived 'planned'",
            joined,
        )
        # The stated item stands in its own section,
        # with its evidence printed — and never in the
        # divergence's.
        self.assertIn(
            "stated divergence — 1 item(s) stand ahead "
            "of the board on their stated evidence (standing, "
            "named, not a defect):",
            joined,
        )
        self.assertIn(
            "- item programme-piece: stored 'in-progress' "
            "stands ahead of the board's derived 'planned' "
            "on its stated evidence: two of the three batches "
            "stand landed; the issue closes when the last "
            "batch lands",
            joined,
        )
        self.assertNotIn(
            "- item programme-piece: stored 'in-progress' -> "
            "derived",
            joined,
        )

    def test_a_derived_tree_passes_and_fix_leaves_it(self):
        self.write("design/roadmap.yaml", DERIVED_ONLY_SOURCE)
        self.run_board("render")
        found = self.run_board("diagnose")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["divergence"], 0)
        self.assertEqual(found.fields["derived"], 1)
        joined = "\n".join(found.lines)
        self.assertIn(
            "diagnosis: stated divergence — 1 item(s) "
            "stand ahead of the board on their stated evidence "
            "(standing, named, not a defect)",
            joined,
        )
        self.assertNotIn("the board has moved past", joined)
        # No remedy this command performs is owed for a
        # stated state: --fix applies nothing and the
        # stored status stands.
        fixed = self.run_board("diagnose", fix=True)
        self.assertEqual(fixed.status, "PASS")
        self.assertIn(
            "fix: nothing to apply", "\n".join(fixed.lines)
        )
        self.assertEqual(
            self.stored_status("programme-piece"), "in-progress"
        )


if __name__ == "__main__":
    unittest.main()
