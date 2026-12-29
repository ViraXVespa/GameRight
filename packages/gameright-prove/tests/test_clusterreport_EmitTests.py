import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove import clusterreport
from gameright.prove.clusterreport import check_report, emit_template, render_template






REPO_ROOT = Path(__file__).resolve().parents[3]


CONSTITUTION = """# Maintenance constitution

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
        write(root, "protocol/maintenance.md", CONSTITUTION)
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
            self.assertIn("protocol/maintenance.md", "\n".join(found.lines))
