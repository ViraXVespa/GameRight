"""Triage tests (issue #728): the speciation's fixtures —
the checks' own line shapes, verbatim in form (the audit's
deciding steps, as fixtures).
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.found import Found
from gameright.prove.triage import (
    BANKING,
    DEFECT,
    DIVERGENCE,
    INDETERMINATE,
    STALE_SURFACE,
    classify_check,
    surface_commands,
)
from gameright.prove.triagereport import triage_report


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


RUNNING = {("prove", "prove"), ("prove", "catalogs"), ("doc", "skills")}


def species_of(entries):
    return [species for species, _rows, _detail in entries]


class SizeClassificationTests(unittest.TestCase):
    def test_stale_row_is_banking_on_a_plain_resave(self):
        lines = [
            "baseline: design/file-cap-baseline.json records 1 "
            "standing file(s); 0 stand as recorded",
            "STALE\tscripts/big.py — the baseline records 12463 "
            "bytes, the file now stands at 11000 bytes",
        ]
        entries = classify_check("file-cap", lines, None, RUNNING)
        self.assertEqual(species_of(entries), [BANKING])
        self.assertIn("plain re-save", entries[0][2])
        self.assertTrue(entries[0][1][0].startswith("STALE\t"))

    def test_new_and_grown_rows_are_unbaselined_banking(self):
        lines = [
            "baseline: design/docs-baseline.json records 2 "
            "standing file(s); 1 stands as recorded",
            "NEW\t15000\tdocs/big.md — over the limit, unbaselined",
            "GREW\t13000\tdocs/grew.md — the baseline records "
            "12000 bytes; growth is new debt",
        ]
        entries = classify_check("docs-size", lines, None, RUNNING)
        self.assertEqual(species_of(entries), [BANKING])
        self.assertIn("unbaselined", entries[0][2])
        self.assertIn("recorded raise", entries[0][2])

    def test_rows_are_not_recounted_as_record_problems(self):
        lines = [
            "baseline: design/file-cap-baseline.json records 1 "
            "standing file(s); 0 stand as recorded",
            "GREW\t19457\tprove.py — the baseline records 18761 "
            "bytes; growth is new debt",
            "design/file-cap-baseline.json: the baseline base "
            "could not be read",
        ]
        entries = classify_check("file-cap", lines, None, RUNNING)
        self.assertEqual(species_of(entries), [BANKING])
        rows = entries[0][1]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows.count(lines[1]), 1)
        self.assertIn("1 baseline-record problem(s)", entries[0][2])

    def test_a_stray_is_a_defect_beside_the_banking(self):
        lines = [
            "baseline: design/script-cap-baseline.json records 1 "
            "standing file(s); 0 stand as recorded",
            "STALE\tscripts/big.gd — the baseline records 12463 "
            "bytes, the file now stands at under the limit or gone",
            "STRAY\taddons/loose.gd",
        ]
        entries = classify_check("script-cap", lines, None, RUNNING)
        self.assertEqual(species_of(entries), [DEFECT, BANKING])
        self.assertTrue(entries[0][1][0].startswith("STRAY\t"))

    def test_over_cap_debt_with_no_baseline_is_a_defect(self):
        lines = [
            "OVER\t15000\tscripts/big.py (python, cap 10000 bytes)",
            "DUPE\tutil.py\tscripts/a/util.py | scripts/b/util.py (python)",
        ]
        entries = classify_check("file-cap", lines, None, RUNNING)
        self.assertEqual(species_of(entries), [DEFECT])
        self.assertIn("no baseline standing", entries[0][2])

    def test_a_ratchet_that_names_no_row_is_indeterminate(self):
        lines = [
            "baseline: design/file-cap-baseline.json records 1 "
            "standing file(s); 1 stands as recorded",
        ]
        entries = classify_check("file-cap", lines, None, RUNNING)
        self.assertEqual(species_of(entries), [INDETERMINATE])


class CatalogsClassificationTests(unittest.TestCase):
    STALE = [
        "FAIL\tgenerated/catalog.md is stale against the "
        "registry (regenerate it)",
    ]

    def test_stale_surface_when_the_build_carries_it(self):
        entries = classify_check("catalogs", self.STALE, set(RUNNING), RUNNING)
        self.assertEqual(species_of(entries), [STALE_SURFACE])

    def test_divergence_when_the_catalog_denominates_more(self):
        surface = set(RUNNING) | {("prove", "triage")}
        entries = classify_check("catalogs", self.STALE, surface, RUNNING)
        self.assertEqual(species_of(entries), [DIVERGENCE])
        self.assertIn("gameright prove triage", entries[0][2])

    def test_a_denominated_reference_is_divergence(self):
        lines = [
            "FAIL\tdocs/prove.md: `gameright prove triage` is "
            "not a registered command",
        ]
        surface = set(RUNNING) | {("prove", "triage")}
        entries = classify_check("catalogs", lines, surface, RUNNING)
        self.assertEqual(species_of(entries), [DIVERGENCE])

    def test_an_undenominated_reference_is_a_defect(self):
        lines = [
            "FAIL\tdocs/prove.md: `gameright prove frobnicate` "
            "is not a registered command",
        ]
        entries = classify_check("catalogs", lines, set(RUNNING), RUNNING)
        self.assertEqual(species_of(entries), [DEFECT])

    def test_no_catalog_reads_stale_as_a_surface(self):
        entries = classify_check("catalogs", self.STALE, None, RUNNING)
        self.assertEqual(species_of(entries), [STALE_SURFACE])


class OtherCheckTests(unittest.TestCase):
    def test_contracts_problems_are_a_real_defect(self):
        lines = [
            "contracts: 144 commands checked",
            "FAIL\tprove triage: handler h is not callable",
        ]
        entries = classify_check("contracts", lines, None, RUNNING)
        self.assertEqual(species_of(entries), [DEFECT])
        self.assertIn("not callable", entries[0][1][0])

    def test_another_checks_lines_are_carried_as_a_defect(self):
        lines = ["load-graph: a route names a doc not in the tree"]
        entries = classify_check("load-graph", lines, None, RUNNING)
        self.assertEqual(species_of(entries), [DEFECT])
        self.assertEqual(entries[0][1], lines)


class ReportTests(unittest.TestCase):
    def test_the_report_speciates_and_names_each_remedy(self):
        lines = ["prove: 2 changed path(s), 2 check(s) selected",
                 "check file-cap: FAIL",
                 "  baseline: design/file-cap-baseline.json records "
                 "1 standing file(s); 0 stand as recorded",
                 "  STALE\tscripts/big.py — the baseline records "
                 "12463 bytes, the file now stands at 11000 bytes",
                 "check catalogs: FAIL"]
        lines += ["  " + ln
                  for ln in CatalogsClassificationTests.STALE]
        umbrella = Found(lines=lines, status="FAIL", fields={})
        found = triage_report(umbrella, set(RUNNING), RUNNING)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["banking"], 1)
        self.assertEqual(found.fields["stale_surface"], 1)
        text = "\n".join(found.lines)
        self.assertIn("2 failure(s) speciated", text)
        self.assertIn("remedy (baseline banking)", text)
        self.assertIn("remedy (stale generated surface)", text)
        self.assertIn("Close out on the whole umbrella", text)

    def test_a_failed_case_is_a_real_defect(self):
        umbrella = Found(
            lines=[
                "prove: 1 changed path(s), 0 check(s) selected",
                "cases: 1 run, 0 recorded skipped, of 1 declared",
                "case gate-holds: FAIL — the judge's evidence",
            ],
            status="FAIL", fields={},
        )
        found = triage_report(umbrella, None, RUNNING)
        self.assertEqual(found.fields["cases_failed"], 1)
        self.assertEqual(found.fields["real_defect"], 1)
        self.assertIn("the judge's evidence", "\n".join(found.lines))

    def test_a_green_umbrella_has_nothing_to_speciate(self):
        umbrella = Found(
            lines=["prove: 1 changed path(s), 1 check(s) selected"],
            status="PASS", fields={},
        )
        found = triage_report(umbrella, None, RUNNING)
        self.assertEqual(found.status, "PASS")
        self.assertIn("no failures to speciate", found.lines[0])

    def test_a_refused_run_is_indeterminate_with_its_lines(self):
        umbrella = Found(
            lines=[
                "prove: the tree's prove ruleset could not be "
                "used; no checks were run.",
                "FAIL\tdesign/prove_rules.yaml: unknown check",
            ],
            status="FAIL",
            fields={"error": "prove-rules-unusable"},
        )
        found = triage_report(umbrella, None, RUNNING)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["indeterminate"], 1)
        self.assertIn("no species can be named", found.lines[0])


class SurfaceCommandsTests(unittest.TestCase):
    def test_catalog_headings_are_the_denominated_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "generated/catalog.md",
                  "### `gameright prove prove`\n\n"
                  "### `gameright prove triage`\n")
            self.assertEqual(
                surface_commands(root),
                {("prove", "prove"), ("prove", "triage")},
            )
            self.assertIsNone(surface_commands(root / "absent"))


if __name__ == "__main__":
    unittest.main()
