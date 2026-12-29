"""Doc code-map sync tests: the landing regeneration (issue #734).

The sync reconciles the map's ticks with the live tree —
mechanically where the tree decides, standing where only a
decision can — and verifies its own reconciliation.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gameright.core import cli
from gameright.doc.codemap import build_check
from gameright.doc.codemapsync import build_sync
from codemapkit import MAP, SCRIPTS, SRC_MAP, SRC_SCRIPTS, make_tree


def write(root: Path, rel: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("extends Node\n", encoding="utf-8")
    return path


class SyncCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def map_text(self) -> str:
        return (self.root / "design" / "code-map.md").read_text(encoding="utf-8")


class SrcTreeCase(SyncCase):
    """The src-roots tree: rows listing individual files, so a
    folder's owner row is derivable."""

    def setUp(self):
        super().setUp()
        make_tree(self.root, map_text=SRC_MAP, scripts=SRC_SCRIPTS)
        (self.root / "design" / "routes.yaml").write_text(
            "code_roots: [src, tools/data]\n", encoding="utf-8"
        )


class ReconcileTests(SrcTreeCase):
    def test_clean_tree_passes_and_writes_nothing(self):
        before = self.map_text()
        found = build_sync(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(self.map_text(), before)

    def test_unmapped_file_joins_its_folders_owner_row(self):
        write(self.root, "src/enemy.gd")
        found = build_sync(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["added"], 1)
        self.assertIn("added: src/enemy.gd -> Core", found.lines)
        self.assertIn("`enemy.gd`", self.map_text())
        check = build_check(self.root)
        self.assertEqual(check.status, "PASS")
        self.assertEqual(check.fields["mapped"], check.fields["scripts"])

    def test_sync_is_idempotent(self):
        write(self.root, "src/enemy.gd")
        first = build_sync(self.root)
        self.assertEqual(first.fields["changed"], 1)
        second = build_sync(self.root)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["changed"], 0)
        self.assertEqual(second.fields["added"], 0)

    def test_missing_tick_is_removed(self):
        (self.root / "src" / "player.gd").unlink()
        found = build_sync(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["removed"], 1)
        self.assertIn("removed: src/player.gd (from Core)", found.lines)
        self.assertNotIn("src/player.gd", self.map_text())

    def test_a_rename_is_a_remove_and_an_add(self):
        (self.root / "src" / "player.gd").unlink()
        write(self.root, "src/hero.gd")
        found = build_sync(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["removed"], 1)
        self.assertEqual(found.fields["added"], 1)
        check = build_check(self.root)
        self.assertEqual(check.fields["unmapped"], 0)
        self.assertEqual(check.fields["missing"], 0)

    def test_dry_run_plans_and_writes_nothing(self):
        write(self.root, "src/enemy.gd")
        before = self.map_text()
        found = build_sync(self.root, dry_run=True)
        self.assertEqual(found.fields["added"], 1)
        self.assertEqual(found.fields["changed"], 1)
        self.assertTrue(found.fields["dry_run"])
        self.assertIn("dry run: nothing was written", found.lines)
        self.assertEqual(self.map_text(), before)


class DoubledRowTests(SyncCase):
    """The doubling specimen (DD #2882, GR #2027, GR #2052):
    a textual merge of two branches that each re-rendered
    the map can keep both copies of one row. The copies are
    one row, not two decisions: the derivation collapses
    them before it reconciles, so the re-render reads
    single. Copies that diverge — one missing a tick the
    other carries — collapse to the union of their live
    cells (GR #2052): the healed row carries every tick
    either copy named. Only a duplicate across distinct
    systems stands as a decision."""

    ALPHA_ROW = (
        "| Alpha | `scripts/alpha.gd` + `alpha_hud.gd`, "
        "`scripts/alpha_util.gd`; folder `scripts/alpha/` |\n"
    )

    def test_a_doubled_row_collapses_and_reads_single(self):
        make_tree(
            self.root,
            map_text=MAP.replace(self.ALPHA_ROW, self.ALPHA_ROW + self.ALPHA_ROW),
        )
        found = build_sync(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["deduped"], 1)
        self.assertEqual(found.fields["duplicate"], 0)
        self.assertTrue(
            any(line.startswith("collapsed: Alpha") for line in found.lines),
            found.lines,
        )
        self.assertEqual(self.map_text().count("| Alpha |"), 1)
        check = build_check(self.root)
        self.assertEqual(check.status, "PASS")

    def test_the_collapse_settles(self):
        make_tree(
            self.root,
            map_text=MAP.replace(self.ALPHA_ROW, self.ALPHA_ROW + self.ALPHA_ROW),
        )
        build_sync(self.root)
        second = build_sync(self.root)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["deduped"], 0)
        self.assertEqual(second.fields["changed"], 0)

    def test_divergent_copies_collapse_to_the_union(self):
        """GR #2052's specimen shape (DD #2882): the standing
        row plus a second copy missing one tick. Under the
        exact-copy form the pair stood as duplicates forever;
        the union collapse heals the row in one pass."""
        deficient = self.ALPHA_ROW.replace(", `scripts/alpha_util.gd`", "")
        make_tree(
            self.root,
            map_text=MAP.replace(self.ALPHA_ROW, self.ALPHA_ROW + deficient),
        )
        found = build_sync(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["deduped"], 1)
        self.assertEqual(found.fields["duplicate"], 0)
        self.assertEqual(self.map_text().count("| Alpha |"), 1)
        self.assertIn("`scripts/alpha_util.gd`", self.map_text())
        check = build_check(self.root)
        self.assertEqual(check.status, "PASS")

    def test_a_tick_only_the_second_copy_carries_is_healed_in(self):
        """The union is computed, not picked: where the first
        copy lacks a tick the second carries, the healed row
        gains it, and the result settles."""
        deficient = self.ALPHA_ROW.replace(", `scripts/alpha_util.gd`", "")
        make_tree(
            self.root,
            map_text=MAP.replace(self.ALPHA_ROW, deficient + self.ALPHA_ROW),
        )
        found = build_sync(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["deduped"], 1)
        self.assertEqual(self.map_text().count("| Alpha |"), 1)
        self.assertIn("alpha_util.gd", self.map_text())
        second = build_sync(self.root)
        self.assertEqual(second.fields["deduped"], 0)
        self.assertEqual(second.fields["changed"], 0)

    def test_distinct_systems_sharing_a_file_stand_as_a_decision(self):
        make_tree(
            self.root,
            map_text=MAP.replace(
                "| Beta | `scripts/beta.gd`, `scripts/beta/` (`scripts/beta/beta_run.gd`) |",
                "| Beta | `scripts/beta.gd`, `scripts/alpha.gd`, `scripts/beta/` (`scripts/beta/beta_run.gd`) |",
            ),
        )
        before = self.map_text()
        found = build_sync(self.root)
        self.assertEqual(found.fields["deduped"], 0)
        self.assertEqual(found.fields["duplicate"], 1)
        self.assertEqual(self.map_text(), before)


class StandingTests(SyncCase):
    def test_file_in_a_folder_two_rows_claim_stands(self):
        make_tree(self.root)
        write(self.root, "scripts/stray.gd")
        before = self.map_text()
        found = build_sync(self.root)
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertEqual(found.fields["standing"], 1)
        self.assertTrue(
            any(
                line.startswith("standing: scripts/stray.gd")
                and "the owner is a decision" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertEqual(self.map_text(), before)

    def test_file_in_a_folder_no_row_claims_stands(self):
        make_tree(self.root)
        write(self.root, "scripts/newdir/x.gd")
        found = build_sync(self.root)
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertTrue(
            any("no row lists a file in scripts/newdir/" in line for line in found.lines),
            found.lines,
        )

    def test_duplicate_stands_and_is_not_touched(self):
        make_tree(
            self.root,
            map_text=MAP.replace(
                "| Gamma | No live files. |",
                "| Gamma | also `scripts/alpha.gd` |",
            ),
        )
        before = self.map_text()
        found = build_sync(self.root)
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertEqual(found.fields["duplicate"], 1)
        self.assertTrue(
            any(line.startswith("standing: DUPLICATE scripts/alpha.gd") for line in found.lines),
            found.lines,
        )
        self.assertEqual(self.map_text(), before)

    def test_basename_listed_elsewhere_stands(self):
        # The candidate row is unique by folder, but the file's
        # basename is already listed in it under a deeper path:
        # add_path's loose name-match would skip, and exact
        # coverage (issue #147) makes the placement a decision.
        make_tree(
            self.root,
            map_text=(
                "# Live code map\n\n"
                "| System | Live files |\n|--------|------------|\n"
                "| Core | `src/main.gd`, `src/deep/mod.gd` |\n"
            ),
            scripts=("src/main.gd", "src/deep/mod.gd", "src/mod.gd"),
        )
        (self.root / "design" / "routes.yaml").write_text(
            "code_roots: [src]\n", encoding="utf-8"
        )
        found = build_sync(self.root)
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertEqual(found.fields["added"], 0)
        self.assertTrue(
            any(
                line.startswith("standing: src/mod.gd")
                and "exact coverage" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_empty_map_leaves_everything_standing(self):
        make_tree(
            self.root,
            map_text="# Live code map\n\n| System | Live files |\n|--------|------------|\n",
            scripts=("scripts/a.gd",),
        )
        found = build_sync(self.root)
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertTrue(
            any("the map has no rows" in line for line in found.lines),
            found.lines,
        )


class RefusalTests(SyncCase):
    def test_missing_map_fails_with_error_field(self):
        make_tree(self.root, scripts=())
        (self.root / "design" / "code-map.md").unlink()
        found = build_sync(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "missing-code-map")

    def test_missing_root_degrades_to_info(self):
        found = build_sync(self.root / "nope")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["found"], 0)

    def test_no_live_code_is_info_not_a_vacuous_pass(self):
        make_tree(
            self.root,
            map_text="# Live code map\n\n| System | Live files |\n|--------|------------|\n",
            scripts=(),
        )
        found = build_sync(self.root)
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertTrue(any("examined nothing" in line for line in found.lines))


class CliTests(SrcTreeCase):
    def test_sync_dispatches_through_the_cli(self):
        write(self.root, "src/enemy.gd")
        stream = io.StringIO()
        code = cli.main(
            ["doc", "code-map", "sync", "--root", str(self.root)],
            stream=stream,
            log_root=self.root,
        )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertIn("RESULT PASS", stream.getvalue())
        self.assertIn("`enemy.gd`", self.map_text())

    def test_check_on_a_stale_tree_exits_zero(self):
        # A stale tree's drift is the regeneration note class:
        # the check exits zero. Since issue #2720 the default
        # serve is the drift form — the finding stands in the
        # drift counts, and its line stands behind --all.
        write(self.root, "src/enemy.gd")
        stream = io.StringIO()
        code = cli.main(
            ["doc", "code-map", "check", "--root", str(self.root)],
            stream=stream,
            log_root=self.root,
        )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertIn(
            "drift: unmapped 1 (derivable 1, unplaceable 0)",
            stream.getvalue(),
        )
        self.assertNotIn("UNMAPPED src/enemy.gd", stream.getvalue())
        stream = io.StringIO()
        code = cli.main(
            ["doc", "code-map", "check", "--all", "--root", str(self.root)],
            stream=stream,
            log_root=self.root,
        )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertIn("UNMAPPED src/enemy.gd", stream.getvalue())


if __name__ == "__main__":
    unittest.main()
