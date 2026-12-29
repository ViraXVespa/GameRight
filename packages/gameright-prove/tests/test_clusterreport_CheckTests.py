import tempfile
import unittest
from pathlib import Path
from gameright.core.registry import GROUP_PROVIDERS, load_registry
from gameright.prove.clusterreport import check_report, emit_template, render_template
from test_clusterreport_EmitTests import FILLED, REPO_ROOT, make_tree, write


class CheckTests(unittest.TestCase):
    def check(self, root: Path, text: str):
        report = write(root, "report.md", text)
        return check_report(root, report)

    def test_filled_report_passes_with_its_facts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            found = self.check(root, FILLED)
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(found.fields["job"], "size-sweep")
            self.assertEqual(found.fields["next"], "extract")
            self.assertEqual(found.fields["cuts"], 2)
            self.assertEqual(found.fields["bytes_before"], 15000)
            self.assertEqual(found.fields["bytes_after"], 8900)
            self.assertTrue(found.fields["verified"])

    def test_the_unfilled_skeleton_fails_on_its_placeholders(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            found = self.check(root, "\n".join(render_template("size-sweep")))
            self.assertEqual(found.status, "FAIL")
            text = "\n".join(found.lines)
            self.assertIn("placeholder", text)
            self.assertGreaterEqual(found.fields["problems"], 4)

    def test_missing_fields_are_all_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            text = FILLED.replace("## Changelog\nchangelog/unreleased/0.2.2-big-split.md\n", "")
            text = text.replace("## Rough edges\nnone\n", "")
            found = self.check(root, text)
            self.assertEqual(found.status, "FAIL")
            joined = "\n".join(found.lines)
            self.assertIn("'Changelog'", joined)
            self.assertIn("'Rough edges'", joined)
            self.assertEqual(found.fields["present"], 4)

    def test_empty_field_is_not_an_answer_but_none_is(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            text = FILLED.replace(
                "src/still.py stands at 11,000 bytes against the 10,000 floor.",
                "",
            )
            found = self.check(root, text)
            self.assertEqual(found.status, "FAIL")
            self.assertIn("'Still over the floor' field is empty", "\n".join(found.lines))
            text = FILLED.replace(
                "src/still.py stands at 11,000 bytes against the 10,000 floor.",
                "nothing stands over the floor",
            ).replace(
                "- src/big.py: 12,000 -> 6,000\n- src/other.py: 3000 -> 2900",
                "none — the job moved files without cutting any",
            )
            found = self.check(root, text)
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(found.fields["cuts"], 0)

    def test_bad_cut_row_and_missing_changelog_are_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            text = FILLED.replace(
                "- src/other.py: 3000 -> 2900", "- src/other.py got smaller"
            ).replace(
                "changelog/unreleased/0.2.2-big-split.md",
                "changelog/unreleased/0.2.2-not-there.md",
            )
            found = self.check(root, text)
            self.assertEqual(found.status, "FAIL")
            joined = "\n".join(found.lines)
            self.assertIn("src/other.py got smaller", joined)
            self.assertIn("0.2.2-not-there.md", joined)
            self.assertIn("does not stand in this tree", joined)

    def test_ids_outside_the_table_are_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            text = FILLED.replace("job: size-sweep", "job: frobnicate").replace(
                "next: extract", "next: teleport"
            )
            found = self.check(root, text)
            self.assertEqual(found.status, "FAIL")
            joined = "\n".join(found.lines)
            self.assertIn("frobnicate", joined)
            self.assertIn("teleport", joined)

    def test_next_none_is_an_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            found = self.check(root, FILLED.replace("next: extract", "next: none"))
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(found.fields["next"], "none")

    def test_out_of_order_fields_are_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            text = FILLED.replace(
                "## Next job\nnext: extract\n\n## Rough edges\nnone",
                "## Rough edges\nnone\n\n## Next job\nnext: extract",
            )
            found = self.check(root, text)
            self.assertEqual(found.status, "FAIL")
            self.assertIn("out of the format's order", "\n".join(found.lines))

    def test_no_constitution_caps_the_verdict_at_info(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp), constitution=False)
            found = self.check(root, FILLED)
            self.assertEqual(found.status, "INFO", found.lines)
            self.assertFalse(found.fields["verified"])
            self.assertIn("unverified", "\n".join(found.lines))

    def test_missing_report_file_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            found = check_report(root, root / "no-such-report.md")
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["error"], "report-not-found")


class RegistrationTests(unittest.TestCase):
    def test_command_registered_and_provider_table_names_prove(self):
        registry = load_registry()
        command = registry.get("status", "cluster-report")
        self.assertIsNotNone(command)
        self.assertIn("gameright-prove", GROUP_PROVIDERS["status"])


class DogfoodTests(unittest.TestCase):
    """This repo's own tree carries the constitution, so the
    skeleton emits against it and names its real jobs."""

    @unittest.skipUnless(
        (REPO_ROOT / "protocol" / "maintenance.md").is_file(),
        "needs the repo tree (the package's own checkout)",
    )
    def test_repo_tree_emits_the_skeleton(self):
        found = emit_template(REPO_ROOT, job_id="size-sweep")
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertIn("## Rough edges", "\n".join(found.lines))


if __name__ == "__main__":
    unittest.main()
