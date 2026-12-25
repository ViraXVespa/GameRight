from roadmapkit import *  # noqa: F401,F403
import json
from roadmapkit import FakeGh, README, TreeCase, clean_gh, gh_issue
from test_roadmap_board import ISSUES_SOURCE


class BoardSnapshotTests(TreeCase):
    """The board snapshot (issue #1257): one board read, held
    still, so a run's repeated derivations stand on the board
    the run started from. The failure this answers: the
    auto-render's second pass re-read the live board minutes
    after the first, an issue closed in between, and the pass
    moved the surfaces the first had settled —
    render-not-idempotent on the board's movement, not the
    render's."""

    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)
        self.write("README.md", README)

    def surfaces(self):
        return {
            rel: (self.root / rel).read_bytes()
            for rel in ("README.md", "ROADMAP.md", "roadmap-badge.json")
        }

    def test_second_render_stands_on_the_first_read(self):
        snap = self.root / "board.json"
        gh = clean_gh()
        found = self.run_render(gh, board_records_out=str(snap))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(snap.is_file())
        before = self.surfaces()
        # The board moves between the passes: issue 11 closes.
        gh.labelled["milestone:M1"][0] = gh_issue(
            11, "CLOSED", ["milestone:M1"], "Claimed"
        )
        found = self.run_render(gh, board_records=str(snap))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(self.surfaces(), before)
        # Without the pin, the same board move re-renders —
        # the pin is what held the surfaces, not stillness.
        found = self.run_render(gh)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertNotEqual(self.surfaces(), before)

    def test_snapshot_missing_a_cited_issue_degrades_named(self):
        snap = self.root / "board.json"
        gh = clean_gh()
        self.run_render(gh, board_records_out=str(snap))
        data = json.loads(snap.read_text(encoding="utf-8"))
        del data["records"]["13"]
        snap.write_text(json.dumps(data), encoding="utf-8")
        found = self.run_render(gh, board_records=str(snap))
        text = "\n".join(found.lines)
        self.assertIn("state NOT derived", text)
        self.assertIn("board snapshot", text)
        self.assertIn("pen-piece", text)

    def test_snapshot_render_reads_no_board_live(self):
        # Issue #1676: the snapshot holds the whole board read —
        # records, row evidence, closing PRs — so a render
        # standing on it makes no `gh` call at all. Before the
        # cure, the second pass re-read the row evidence (one
        # body-and-comments view per cited issue) and the
        # merged-PR list live, and paid nearly the whole board
        # read a second time.
        snap = self.root / "board.json"
        gh = clean_gh()
        found = self.run_render(gh, board_records_out=str(snap))
        self.assertEqual(found.status, "PASS", found.lines)
        before = self.surfaces()
        silent = FakeGh()
        found = self.run_render(silent, board_records=str(snap))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(silent.calls, [])
        self.assertEqual(self.surfaces(), before)

    def test_snapshot_without_evidence_degrades_named(self):
        # A records-only snapshot — captured before the row
        # evidence and the closing-PR read joined the one
        # board read — cannot stand for a whole derivation,
        # and the refusal names what it lacks.
        snap = self.root / "board.json"
        gh = clean_gh()
        self.run_render(gh, board_records_out=str(snap))
        data = json.loads(snap.read_text(encoding="utf-8"))
        del data["evidence"]
        del data["closing_prs"]
        snap.write_text(json.dumps(data), encoding="utf-8")
        found = self.run_render(gh, board_records=str(snap))
        text = "\n".join(found.lines)
        self.assertIn("state NOT derived", text)
        self.assertIn("board snapshot", text)
        self.assertIn("row evidence", text)
