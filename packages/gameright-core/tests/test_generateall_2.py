from generateallkit import *  # noqa: F401,F403
import unittest
from gameright.core import cli, generategate
from gameright.core.generateall import generate_all_run
from gameright.core.mergeregen import GeneratedSurface
from gameright.core.registry import load_registry
from generateallkit import RemoteFixture, commit_all, git, roadmap_tree, roadmap_yaml


class BaselinesGatePricingTests(unittest.TestCase):
    """Issue #1956: the baselines surface's gate prices its
    derivation's read set, not the whole tree — a change
    outside the checks' sweep leaves the priced inputs
    standing, and a change inside it moves them. The
    surface's conflict caution stays tree-wide; only the
    pricing narrows."""

    DECL = GeneratedSurface(
        "baselines",
        ("design/file-cap-baseline.json",),
        ("design/file-cap-baseline.json",),
        (),
        tree_wide=True,
        gate_sources=("src/", "design/", "docs/", ".grok/skills/"),
    )
    IDS = {
        "src/big.py": "blob:1",
        "design/routes.yaml": "blob:2",
        "design/file-cap-baseline.json": "blob:3",
        "generated/catalog.md": "blob:4",
        ".github/workflows/gameright.yml": "blob:5",
        "docs/prove.md": "blob:6",
        "README.md": "blob:7",
    }

    def test_the_priced_set_is_the_read_set(self):
        priced = generategate.surface_inputs(self.DECL, dict(self.IDS))
        self.assertEqual(
            sorted(priced),
            [
                "README.md",
                "design/file-cap-baseline.json",
                "design/routes.yaml",
                "docs/prove.md",
                "src/big.py",
            ],
        )

    def test_a_change_outside_the_sweep_leaves_the_pricing_standing(self):
        before = generategate.surface_inputs(self.DECL, dict(self.IDS))
        moved = dict(self.IDS)
        moved["generated/catalog.md"] = "blob:changed"
        moved[".github/workflows/gameright.yml"] = "blob:changed"
        after = generategate.surface_inputs(self.DECL, moved)
        self.assertEqual(before, after)

    def test_a_change_inside_the_sweep_moves_the_pricing(self):
        before = generategate.surface_inputs(self.DECL, dict(self.IDS))
        moved = dict(self.IDS)
        moved["src/big.py"] = "blob:changed"
        after = generategate.surface_inputs(self.DECL, moved)
        self.assertNotEqual(before, after)


class PullTests(unittest.TestCase):
    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self.remote = RemoteFixture()
        self.addCleanup(self.remote.close)

    def test_pull_merges_a_moved_main_and_leaves_its_render_to_the_merge(self):
        # The pull still merges a moved main whole; what
        # changed at GR #2027 is the drift's owner: the
        # roadmap renders at the merge, so the remake leaves
        # the merged tree's stale copy standing — the merge
        # act renders it on the merged tree — and names the
        # surface as standing outside the remake.
        self.remote.advance_main(
            "design/roadmap.yaml", roadmap_yaml("Moved piece")
        )
        (self.remote.seat / "notes.txt").write_text(
            "alpha\nbeta\ngamma\ndelta\n", encoding="utf-8", newline="\n"
        )
        commit_all(self.remote.seat, "The seat's own work")
        found = generate_all_run(self.remote.seat, merge=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["pulled_ref"], "origin/main")
        # The asked merge is the report's headline: its line
        # stands first, before any render line.
        self.assertIn("--merge was asked", found.lines[0])
        self.assertIn("first act", found.lines[0])
        ancestor = git(
            self.remote.seat,
            "merge-base", "--is-ancestor", "origin/main", "HEAD",
            check=False,
        )
        self.assertEqual(ancestor.returncode, 0)
        source = (self.remote.seat / "design" / "roadmap.yaml").read_text(
            encoding="utf-8"
        )
        self.assertIn("Moved piece", source)
        rendered = (self.remote.seat / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertNotIn("Moved piece", rendered)
        self.assertTrue(
            any(
                line.startswith("Publish-rendered:") and "roadmap" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_pull_refuses_unasked_when_main_has_moved(self):
        # Issue #1676: the default pull does not merge. A
        # branch standing behind the default refuses, naming
        # the unrun merge; HEAD does not move and nothing is
        # rendered — the phantom-merge form, refused.
        self.remote.advance_main(
            "design/roadmap.yaml", roadmap_yaml("Moved piece")
        )
        (self.remote.seat / "notes.txt").write_text(
            "alpha\nbeta\ngamma\ndelta\n", encoding="utf-8", newline="\n"
        )
        commit_all(self.remote.seat, "The seat's own work")
        head_before = git(self.remote.seat, "rev-parse", "HEAD").stdout.strip()
        found = generate_all_run(self.remote.seat)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "pull-not-asked")
        self.assertTrue(
            any("--merge" in line for line in found.lines),
            found.lines,
        )
        head_after = git(self.remote.seat, "rev-parse", "HEAD").stdout.strip()
        self.assertEqual(head_before, head_after)
        rendered = (self.remote.seat / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertNotIn("Moved piece", rendered)

    def test_pull_already_current_remakes_over_the_standing_tree(self):
        found = generate_all_run(self.remote.seat)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["pulled_ref"], "")
        self.assertTrue(
            any("already stands in" in line for line in found.lines),
            found.lines,
        )

    def test_a_merge_rendered_conflict_stops_the_pull_and_names_the_merge_act(self):
        # GR #2027: a conflict on a merge-rendered surface's
        # file is not the resolver's — the refusal names the
        # take-a-side form and the merge act that re-renders
        # the surface on the merged tree.
        self.remote.advance_main("ROADMAP.md", "# Their render\n")
        (self.remote.seat / "ROADMAP.md").write_text(
            "# Our render\n", encoding="utf-8", newline="\n"
        )
        commit_all(self.remote.seat, "Our render, by hand for the specimen")
        found = generate_all_run(self.remote.seat, merge=True)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "pull-stopped")
        self.assertIn("ROADMAP.md", found.fields["conflicted"])
        self.assertTrue(
            any(
                "render at the Pages publish" in line and "merge-render" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertFalse(
            any("setup merge-driver" in line for line in found.lines),
            found.lines,
        )
        merge_head = git(
            self.remote.seat, "rev-parse", "--verify", "--quiet",
            "MERGE_HEAD", check=False,
        )
        self.assertEqual(merge_head.returncode, 0)

    def test_a_hand_conflict_stops_the_pull_and_names_the_file(self):
        self.remote.advance_main("notes.txt", "alpha\nbeta\nGAMMA\n")
        (self.remote.seat / "notes.txt").write_text(
            "alpha\nbeta\ngamma-prime\n", encoding="utf-8", newline="\n"
        )
        commit_all(self.remote.seat, "Our notes")
        found = generate_all_run(self.remote.seat, merge=True)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "pull-stopped")
        self.assertIn("notes.txt", found.fields["conflicted"])
        self.assertTrue(
            any("a person's to resolve" in line for line in found.lines),
            found.lines,
        )


class RefusalTests(unittest.TestCase):
    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self.tree = roadmap_tree()
        self.addCleanup(self.tree.close)

    def test_a_merge_in_progress_refuses_with_and_without_the_pull(self):
        git(self.tree.work, "switch", "-q", "-c", "side")
        (self.tree.work / "notes.txt").write_text(
            "alpha\nbeta\nside\n", encoding="utf-8", newline="\n"
        )
        commit_all(self.tree.work, "Side")
        git(self.tree.work, "switch", "-q", "main")
        (self.tree.work / "notes.txt").write_text(
            "alpha\nbeta\nmain\n", encoding="utf-8", newline="\n"
        )
        commit_all(self.tree.work, "Main")
        git(self.tree.work, "merge", "--no-edit", "side", check=False)
        for pull in (True, False):
            found = generate_all_run(self.tree.work, pull=pull)
            self.assertEqual(found.status, "FAIL", found.lines)
            self.assertEqual(found.fields["error"], "merge-in-progress")
        rendered = (self.tree.work / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("First piece", rendered)


if __name__ == "__main__":
    unittest.main()
