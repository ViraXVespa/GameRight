import tempfile
import unittest
from pathlib import Path
from gameright.prove.baselines import (
    _write_cap_baseline,
    baseline_base_problems,
)
from gameright.prove.filecap import file_cap
from test_component_tier_FileComponentsDeclarationTests import CAP, ROUTES, component_records, sized, write


class FileCapComponentTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", ROUTES)
        sized(self.root, "src/a.py", 60)
        sized(self.root, "src/b.py", 50)

    def _save(self, **kwargs):
        return file_cap(self.root, save_baseline=CAP, **kwargs)

    def test_totals_print_without_a_baseline(self):
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("COMPONENT\t110\twhole (2 file(s))", found.lines)
        # Overlap: a.py stands in both components and counts
        # toward each — components are independent totals.
        self.assertIn("COMPONENT\t60\talpha (1 file(s))", found.lines)
        self.assertIn("COMPONENT\t0\tempty (0 file(s))", found.lines)
        self.assertEqual(found.fields["components"], 3)

    def test_first_save_banks_totals_without_an_allowance(self):
        saved = self._save()
        self.assertEqual(saved.status, "PASS", saved.lines)
        banked = component_records(self.root, CAP)
        self.assertEqual(
            {name: record["bytes"] for name, record in banked.items()},
            {"whole": 110, "alpha": 60, "empty": 0},
        )
        judged = file_cap(self.root)
        self.assertEqual(judged.status, "PASS", judged.lines)
        self.assertEqual(judged.fields["components_baselined"], 3)
        self.assertEqual(judged.fields["components_unbaselined"], 0)

    def test_growth_under_every_file_cap_still_fails_the_total(self):
        self._save()
        sized(self.root, "src/a.py", 70)  # under the 100-byte cap
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["over"], 0)
        self.assertTrue(
            any(line.startswith("COMPONENT-GREW\t120\twhole") for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any(line.startswith("COMPONENT-GREW\t70\talpha") for line in found.lines),
            found.lines,
        )
        self.assertEqual(found.fields["components_unbaselined"], 2)

    def test_resave_of_growth_refuses_without_the_pair(self):
        self._save()
        sized(self.root, "src/a.py", 70)
        refused = self._save()
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["error"], "baseline-raise-refused")
        self.assertTrue(
            any("the component whole would rise 110 -> 120" in line for line in refused.lines),
            refused.lines,
        )
        # Nothing was written: the banked total still stands.
        self.assertEqual(component_records(self.root, CAP)["whole"]["bytes"], 110)

    def test_resave_of_growth_banks_under_the_pair_with_its_record(self):
        self._save()
        sized(self.root, "src/a.py", 70)
        saved = self._save(allow_raise=("the subsystem grew", "#748"))
        self.assertEqual(saved.status, "PASS", saved.lines)
        record = component_records(self.root, CAP)["whole"]
        self.assertEqual(record["bytes"], 120)
        self.assertEqual(
            record["raises"],
            [
                {
                    "from": 110,
                    "to": 120,
                    "reason": "the subsystem grew",
                    "issue": "#748",
                }
            ],
        )
        self.assertEqual(file_cap(self.root).status, "PASS")

    def test_shrunk_total_is_stale_and_banks_on_a_plain_resave(self):
        self._save()
        sized(self.root, "src/b.py", 40)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(line.startswith("COMPONENT-STALE\twhole") for line in found.lines),
            found.lines,
        )
        self.assertEqual(found.fields["components_stale"], 1)
        saved = self._save()
        self.assertEqual(saved.status, "PASS", saved.lines)
        self.assertEqual(component_records(self.root, CAP)["whole"]["bytes"], 100)
        self.assertEqual(file_cap(self.root).status, "PASS")

    def test_undeclared_component_stands_stale_until_banked(self):
        self._save()
        write(
            self.root,
            "design/routes.yaml",
            ROUTES.replace("  alpha:\n    paths: [src/a.py]\n", ""),
        )
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                line.startswith("COMPONENT-STALE\talpha")
                and "no longer declared" in line
                for line in found.lines
            ),
            found.lines,
        )
        self._save()
        self.assertNotIn("alpha", component_records(self.root, CAP))

    def test_sliced_run_totals_nothing(self):
        self._save()
        sized(self.root, "src/a.py", 70)
        found = file_cap(self.root, type_name="python")
        self.assertFalse(
            any(line.startswith("COMPONENT") for line in found.lines),
            found.lines,
        )
        self.assertNotIn("components", found.fields)

    def test_broken_declaration_fails_the_check(self):
        write(
            self.root,
            "design/routes.yaml",
            ROUTES.replace(
                "  alpha:\n    paths: [src/a.py]\n",
                "  alpha:\n    paths: [src/a.py]\n    limit: 5\n",
            ),
        )
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "file-components-unreadable")

    def test_foreign_save_carries_component_records_forward(self):
        # A save that owns no components (the writers' None
        # form, as the Godot cap's saves run) never eats the
        # records it does not judge.
        self._save()
        refused = _write_cap_baseline(self.root, CAP, {}, {})
        self.assertEqual(refused, [])
        self.assertEqual(
            component_records(self.root, CAP)["whole"]["bytes"], 110
        )

    def test_component_record_form_survives_a_resave(self):
        # An entry the save does not change is written back as
        # its own span, byte for byte (issue #562's form
        # preservation covers the new record kind).
        write(
            self.root,
            CAP,
            '[{"component": "alpha", "bytes": 60}, '
            '{"component": "whole", "bytes": 110}]\n',
        )
        sized(self.root, "src/b.py", 55)  # whole grows; alpha stands
        saved = self._save(allow_raise=("growth", "#748"))
        self.assertEqual(saved.status, "PASS", saved.lines)
        text = (self.root / CAP).read_text(encoding="utf-8")
        self.assertIn('{"component": "alpha", "bytes": 60}', text)
        self.assertEqual(component_records(self.root, CAP)["whole"]["bytes"], 115)
