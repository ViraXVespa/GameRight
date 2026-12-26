import tempfile
import unittest
from pathlib import Path
from gameright.doc.codemap import (
    CLUSTER_SHAPES,
    add_path,
    build_check,
    build_patch,
    build_row,
    build_sweep,
    duplicate_rows,
    file_is_mapped,
    find_system,
    listed_file_paths,
    live_code,
    matches,
    parse_cm_rows,
    parse_rows,
    remove_path,
    rename_path,
    row_paths,
)
from codemapkit import CM_MAP, MAP, PY_FILES, PY_MAP, SCRIPTS, SRC_SCRIPTS, TreeCase, make_cm_tree, make_python_tree, make_src_tree, make_tree


class CmCheckTests(unittest.TestCase):
    """The CM- grammar (issue #1473): a tree carrying
    design/codemap.md is checked in that grammar's own
    terms — never `error=missing-code-map`."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_cm_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_clean_cm_tree_passes_in_its_own_grammar(self):
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["grammar"], "cm")
        self.assertEqual(found.fields["rows"], 3)
        body = "\n".join(found.lines)
        self.assertIn("design/codemap.md (the CM- grammar)", body)
        self.assertIn("rows: 3 — planned 2, active 1, retired 0", body)

    def test_the_format_explanation_table_is_not_rows(self):
        # The grammar's own file carries a Column/Meaning
        # table before the seed table; its ID/Area/Code/
        # Status lines are prose about the columns, not
        # rows — the parse reads only the seed table.
        rows, problems = parse_cm_rows(CM_MAP)
        self.assertEqual(problems, [])
        self.assertEqual(
            [r.id for r in rows],
            ["CM-systems", "CM-systems-progression", "CM-overview"],
        )

    def test_malformed_id_is_a_named_refusal(self):
        make_cm_tree(self.root, CM_MAP.replace("CM-overview", "overview"))
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "malformed-cm-codemap")
        self.assertIn("'overview'", "\n".join(found.lines))

    def test_unknown_status_is_a_named_refusal(self):
        make_cm_tree(self.root, CM_MAP.replace("| planned |", "| pending |", 1))
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("'pending'", "\n".join(found.lines))

    def test_duplicate_id_is_a_named_refusal(self):
        make_cm_tree(
            self.root,
            CM_MAP + "| CM-overview | overview | design/overview.md | — | retired |\n",
        )
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("stands twice", "\n".join(found.lines))

    def test_short_row_is_a_named_refusal(self):
        make_cm_tree(
            self.root,
            CM_MAP.replace(
                "| CM-overview | overview | design/overview.md | — | planned |",
                "| CM-overview | overview |",
            ),
        )
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("carries five cells", "\n".join(found.lines))

    def test_no_cm_table_is_a_named_refusal(self):
        make_cm_tree(self.root, "# Codemap\n\nNo table stands here.\n")
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("no CM table", "\n".join(found.lines))

    def test_carried_grammar_wins_when_both_maps_stand(self):
        make_tree(self.root)
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertNotIn("grammar", found.fields)


class CheckTests(TreeCase):
    def test_clean_tree_passes_with_counts(self):
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["scripts"], len(SCRIPTS))
        self.assertEqual(found.fields["mapped"], len(SCRIPTS))
        self.assertEqual(found.fields["rows"], 3)

    def test_unmapped_script_is_a_regeneration_note_not_a_failure(self):
        # Issue #734: an unmapped script is derived staleness —
        # the landing sync's input, named as a note. The check
        # fails only what regeneration cannot take (a duplicate,
        # an unreadable input). The specimen map narrows Beta
        # to its subfolder: the kit map's scripts/ is claimed
        # by Alpha and Beta both, which is issue #2021's
        # ambiguous case (tested below), not this one — here
        # scripts/ has exactly one claimant, so the stray and
        # the unlisted beta.gd are both derivable notes.
        make_tree(
            self.root,
            map_text=MAP.replace(
                "`scripts/beta.gd`, `scripts/beta/` (`scripts/beta/beta_run.gd`)",
                "`scripts/beta/beta_run.gd`",
            ),
        )
        stray = self.root / "scripts" / "stray.gd"
        stray.write_text("extends Node\n", encoding="utf-8")
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unmapped"], 2)
        self.assertEqual(found.fields["ambiguous"], 0)
        self.assertIn("UNMAPPED scripts/stray.gd", found.lines)
        self.assertTrue(any(line.startswith("note:") for line in found.lines))

    def test_unmapped_script_in_a_folder_two_rows_claim_fails(self):
        # Issue #2021: the kit map's scripts/ is claimed by
        # Alpha and Beta both, so a new script there is a file
        # the landing sync cannot place — it stands with the
        # owner named as a decision. The check fails it with
        # the rows named, as it fails a duplicate; calling it
        # a regeneration note certified a placement the
        # machinery never makes.
        stray = self.root / "scripts" / "stray.gd"
        stray.write_text("extends Node\n", encoding="utf-8")
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unmapped"], 1)
        self.assertEqual(found.fields["ambiguous"], 1)
        self.assertTrue(
            any(
                line.startswith("AMBIGUOUS scripts/stray.gd")
                and "Alpha" in line
                and "Beta" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertFalse(any(line.startswith("note:") for line in found.lines))

    def test_missing_listed_file_is_a_regeneration_note(self):
        (self.root / "scripts" / "beta.gd").unlink()
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["missing"], 1)
        self.assertIn("MISSING scripts/beta.gd", found.lines)
        self.assertTrue(any(line.startswith("note:") for line in found.lines))

    def test_duplicate_fails_with_both_rows(self):
        make_tree(
            self.root,
            map_text=MAP.replace(
                "| Gamma | No live files. |",
                "| Gamma | also `scripts/alpha.gd` |",
            ),
        )
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["duplicate"], 1)
        self.assertTrue(any("DUPLICATE scripts/alpha.gd" in line for line in found.lines))

    def test_missing_map_fails_with_error_field(self):
        (self.root / "design" / "code-map.md").unlink()
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "missing-code-map")

    def test_missing_root_degrades_to_info(self):
        found = build_check(self.root / "nope")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["found"], 0)
