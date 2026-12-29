"""The code-map check's served-body form (issue #2720): the
drift form as the default, the whole listing behind --all.

The judge's Found stands whole as the machine record; these
specimens read the shaped serve (codemap/bodyform.py) and the
command boundary that applies it."""
import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli
from gameright.core.contract.result import DEFAULT_MAX_BYTES, DEFAULT_MAX_LINES
from gameright.doc.codemap import build_check, build_check_sets
from gameright.doc.codemap.bodyform import drift_body
from codemapkit import MAP, SCRIPTS, make_cm_tree, make_tree


ALL_CLASSES_MAP = """# Live code map

| System | Live files |
|--------|------------|
| Alpha | `scripts/alpha/alpha.gd` |
| Beta | `scripts/beta/beta.gd`, `scripts/gone.gd` |
| Gamma | also `scripts/beta/beta.gd` |
| Delta | `scripts/shared/delta.gd` |
| Epsilon | `scripts/shared/epsilon.gd` |
"""


ALL_CLASSES_SCRIPTS = (
    "scripts/alpha/alpha.gd",
    "scripts/alpha/new.gd",
    "scripts/beta/beta.gd",
    "scripts/shared/delta.gd",
    "scripts/shared/epsilon.gd",
    "scripts/shared/new.gd",
    "scripts/ownerless/thing.gd",
)


class AllClassesCase(unittest.TestCase):
    """One planted tree carrying every drift class: a derivable
    unmapped script (its folder claimed by exactly one row), an
    unplaceable one (no row claims its folder), an ambiguous
    one (two rows claim its folder), a missing listed file,
    and a duplicate."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_tree(
            Path(self._tmp.name),
            map_text=ALL_CLASSES_MAP,
            scripts=ALL_CLASSES_SCRIPTS,
        )

    def tearDown(self):
        self._tmp.cleanup()

    def shaped(self):
        found, unplaceable, ambiguous = build_check_sets(self.root)
        return found, drift_body(
            found, unplaceable=unplaceable, ambiguous=ambiguous
        )


class DriftFormTests(AllClassesCase):
    def test_the_judged_sets_stand_beside_the_found(self):
        _found, unplaceable, ambiguous = build_check_sets(self.root)
        self.assertEqual(unplaceable, frozenset({"scripts/ownerless/thing.gd"}))
        self.assertEqual(ambiguous, frozenset({"scripts/shared/new.gd"}))

    def test_failure_set_stands_in_full(self):
        _found, shaped = self.shaped()
        self.assertEqual(shaped.status, "FAIL")
        self.assertIn("UNMAPPED scripts/ownerless/thing.gd", shaped.lines)
        self.assertTrue(
            any(
                line.startswith("DUPLICATE scripts/beta/beta.gd")
                for line in shaped.lines
            )
        )
        self.assertTrue(
            any(
                line.startswith("AMBIGUOUS scripts/shared/new.gd")
                for line in shaped.lines
            )
        )

    def test_derivable_and_missing_lines_drop_to_the_counts(self):
        _found, shaped = self.shaped()
        self.assertNotIn("UNMAPPED scripts/alpha/new.gd", shaped.lines)
        self.assertNotIn("MISSING scripts/gone.gd", shaped.lines)
        self.assertIn(
            "drift: unmapped 3 (derivable 1, unplaceable 1) "
            "ambiguous 1 missing 1 duplicate 1",
            shaped.lines,
        )
        self.assertIn(
            "population: the derivable drift's lines stand "
            "behind --all",
            shaped.lines,
        )
        note = next(line for line in shaped.lines if line.startswith("note:"))
        self.assertIn("stand as counts in the drift line below", note)
        self.assertNotIn("lines above", note)

    def test_status_and_fields_stand_as_judged(self):
        found, shaped = self.shaped()
        self.assertEqual(shaped.status, found.status)
        self.assertEqual(shaped.fields, found.fields)

    def test_the_api_found_stands_whole(self):
        found = build_check(self.root)
        self.assertIn("UNMAPPED scripts/alpha/new.gd", found.lines)
        self.assertIn("MISSING scripts/gone.gd", found.lines)
        self.assertIn("UNMAPPED scripts/ownerless/thing.gd", found.lines)

    def test_drift_form_reads_whole_inside_the_budget(self):
        # The card's acceptance specimen: on a drifted tree the
        # drift form reads whole inside the stdout budget (the
        # contract's own constants), no store round-trip.
        _found, shaped = self.shaped()
        body = "\n".join(shaped.lines)
        self.assertLessEqual(len(shaped.lines), DEFAULT_MAX_LINES)
        self.assertLessEqual(len(body), DEFAULT_MAX_BYTES)


class ServedFormTests(AllClassesCase):
    """The command boundary: the default serve is the drift
    form; --all serves the judge's standing body exactly."""

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(
            argv,
            stream=stream,
            log_root=Path(self._tmp.name) / "wdb-logs",
        )
        return code, stream.getvalue().splitlines()

    def test_default_serve_is_the_drift_form(self):
        code, lines = self.run_cli(
            ["doc", "code-map", "check", "--root", str(self.root)]
        )
        self.assertEqual(code, 1)
        self.assertTrue(lines[-1].startswith("RESULT FAIL"))
        body = lines[:-1]
        self.assertNotIn("UNMAPPED scripts/alpha/new.gd", body)
        self.assertIn("UNMAPPED scripts/ownerless/thing.gd", body)

    def test_all_serves_the_standing_body_exactly(self):
        code, lines = self.run_cli(
            ["doc", "code-map", "check", "--all", "--root", str(self.root)]
        )
        self.assertEqual(code, 1)
        self.assertEqual(lines[:-1], build_check(self.root).lines)


class QuietFormTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_passing_run_serves_the_header_and_the_counts(self):
        make_tree(self.root)
        found, unplaceable, ambiguous = build_check_sets(self.root)
        shaped = drift_body(
            found, unplaceable=unplaceable, ambiguous=ambiguous
        )
        self.assertEqual(shaped.status, "PASS")
        self.assertEqual(shaped.lines[:-1], found.lines)
        self.assertEqual(
            shaped.lines[-1],
            "drift: unmapped 0 (derivable 0, unplaceable 0) "
            "ambiguous 0 missing 0 duplicate 0",
        )

    def test_derivable_only_drift_still_passes_in_the_drift_form(self):
        make_tree(
            self.root,
            map_text=MAP.replace(
                "`scripts/beta.gd`, `scripts/beta/` (`scripts/beta/beta_run.gd`)",
                "`scripts/beta/beta_run.gd`",
            ),
            scripts=SCRIPTS + ("scripts/stray.gd",),
        )
        found, unplaceable, ambiguous = build_check_sets(self.root)
        shaped = drift_body(
            found, unplaceable=unplaceable, ambiguous=ambiguous
        )
        self.assertEqual(shaped.status, "PASS")
        self.assertEqual(found.fields["unmapped"], 2)
        self.assertNotIn("UNMAPPED scripts/stray.gd", shaped.lines)
        self.assertIn(
            "drift: unmapped 2 (derivable 2, unplaceable 0) "
            "ambiguous 0 missing 0 duplicate 0",
            shaped.lines,
        )

    def test_refusal_stands_as_composed(self):
        make_tree(self.root)
        (self.root / "design" / "code-map.md").unlink()
        found, unplaceable, ambiguous = build_check_sets(self.root)
        shaped = drift_body(
            found, unplaceable=unplaceable, ambiguous=ambiguous
        )
        self.assertEqual(shaped.fields["error"], "missing-code-map")
        self.assertEqual(shaped.lines, found.lines)

    def test_cm_grammar_form_stands_as_composed(self):
        make_cm_tree(self.root)
        found, unplaceable, ambiguous = build_check_sets(self.root)
        shaped = drift_body(
            found, unplaceable=unplaceable, ambiguous=ambiguous
        )
        self.assertEqual(shaped.fields["grammar"], "cm")
        self.assertEqual(shaped.lines, found.lines)


if __name__ == "__main__":
    unittest.main()
