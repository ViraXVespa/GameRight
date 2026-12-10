"""Cluster-report tests: the per-cluster report format as data
— the emitted skeleton, and the checker's validation of a
filled report against the format and the tree's own job table
(issue #276).

The format's fields are the constitution's (protocol/
refactorer.md, "The report"); the skeleton and the checker
render from the one REPORT_FIELDS list, and these tests hold
them to it: the emitted skeleton carries every field in order,
and checking the unfilled skeleton fails on its placeholders —
a report is produced in the format, not remembered in it.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.registry import GROUP_PROVIDERS, load_registry
from gameright.prove import clusterreport
from gameright.prove.clusterreport import check_report, emit_template, render_template

REPO_ROOT = Path(__file__).resolve().parents[3]

CONSTITUTION = """# Refactorer constitution

Status: open
Read when: test fixture

## The job table

```yaml
jobs:
  size-sweep:
    goal: Every file under the floor.
    tools: [gameright prove file-cap]
  extract:
    goal: Every duplicate has one owner.
    tools: [gameright prove dupes]
```
"""

FILLED = """# Cluster report — size-sweep

## Change
change: https://example.invalid/pull/1
job: size-sweep

## Files cut
- src/big.py: 12,000 -> 6,000
- src/other.py: 3000 -> 2900

## Changelog
changelog/unreleased/0.2.2-big-split.md

## Still over the floor
src/still.py stands at 11,000 bytes against the 10,000 floor.

## Next job
next: extract

## Rough edges
none
"""


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def make_tree(root: Path, constitution: bool = True) -> Path:
    if constitution:
        write(root, "protocol/refactorer.md", CONSTITUTION)
    write(root, "changelog/unreleased/0.2.2-big-split.md", "bump: patch\n")
    return root


class EmitTests(unittest.TestCase):
    def test_skeleton_carries_every_field_in_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            found = emit_template(root)
            self.assertEqual(found.status, "INFO")
            text = "\n".join(found.lines)
            positions = [
                text.index(f"## {heading}")
                for _key, heading, _c in clusterreport.REPORT_FIELDS
            ]
            self.assertEqual(positions, sorted(positions))

    def test_job_stamp_validated_against_the_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            found = emit_template(root, job_id="extract")
            self.assertEqual(found.status, "INFO")
            self.assertIn("job: extract", "\n".join(found.lines))
            found = emit_template(root, job_id="frobnicate")
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["error"], "unknown-job")
            self.assertIn("size-sweep", "\n".join(found.lines))

    def test_no_constitution_refuses_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp), constitution=False)
            found = emit_template(root)
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["error"], "job-table-unusable")
            self.assertIn("protocol/refactorer.md", "\n".join(found.lines))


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
        self.assertEqual(
            command.handler, "gameright.prove.clusterreport:cluster_report_cmd"
        )
        self.assertIn("gameright-prove", GROUP_PROVIDERS["status"])


class DogfoodTests(unittest.TestCase):
    """This repo's own tree carries the constitution, so the
    skeleton emits against it and names its real jobs."""

    @unittest.skipUnless(
        (REPO_ROOT / "protocol" / "refactorer.md").is_file(),
        "needs the repo tree (the package's own checkout)",
    )
    def test_repo_tree_emits_the_skeleton(self):
        found = emit_template(REPO_ROOT, job_id="size-sweep")
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertIn("## Rough edges", "\n".join(found.lines))


if __name__ == "__main__":
    unittest.main()
