import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.found import Found
from gameright.prove.botstatus import bot_status, read_job_table






REPO_ROOT = Path(__file__).resolve().parents[3]


CONSTITUTION = """# Maintenance constitution

Status: open
Read when: test fixture

## The job table

| Job | Goal | Served by |
|---|---|---|
| size-sweep | Every file under the floor. | `gameright prove file-cap` |
| frobnicate | Every frob is nicated. | `gameright prove file-cap` |

```yaml
jobs:
  size-sweep:
    goal: Every file under the floor.
    tools: [gameright prove file-cap]
  frobnicate:
    goal: Every frob is nicated.
    tools: [gameright prove file-cap]
```
"""


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *argv], check=True, capture_output=True, text=True
    )


def make_git_repo(root: Path) -> Path:
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    write(root, ".gitignore", "__pycache__/\n")
    return root


def commit_all(root: Path, message: str = "commit") -> str:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)
    out = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    )
    return out.stdout.strip()


def stub_module(testcase, name: str, **attrs) -> None:
    """Stand a fake module in sys.modules for one test."""
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    saved = sys.modules.get(name)
    sys.modules[name] = module

    def restore() -> None:
        if saved is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = saved

    testcase.addCleanup(restore)


def block_module(testcase, name: str) -> None:
    """Make importing `name` fail for one test (a None sys.modules
    entry makes importlib raise ImportError)."""
    saved = sys.modules.get(name)
    sys.modules[name] = None

    def restore() -> None:
        if saved is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = saved

    testcase.addCleanup(restore)


def stub_extract_quiet(testcase) -> None:
    def dupes_check(root, **kwargs):
        return Found(
            lines=["dupes header", "summary findings=0"],
            status="INFO",
            fields={"findings": 0, "new": 0, "stale": 0, "nowhy": 0, "kept": 0},
        )

    stub_module(testcase, "gameright.godot.prove", dupes_check=dupes_check)


def stub_relocate_quiet(testcase) -> None:
    def build_check(root):
        return Found(
            lines=["# code-map check", "rows: 1  scripts: 1  mapped: 1"],
            status="PASS",
            fields={"scripts": 1, "unmapped": 0, "missing": 0, "duplicate": 0},
        )

    stub_module(testcase, "gameright.doc.codemap", build_check=build_check)


def stub_tasks(testcase, tasks: dict) -> None:
    """Stand the doc toolset's task loader in sys.modules with a
    fixed task set — the same seam as the codemap stub above."""

    def load_tasks(root):
        return tasks

    def split_needs(raw):
        return [
            part.strip()
            for part in (raw or "").split(",")
            if part.strip() and part.strip() != "none"
        ]

    stub_module(
        testcase, "gameright.doc.tasks",
        load_tasks=load_tasks, split_needs=split_needs,
    )


def task_row(tid: str, owner: str, status: str, title: str, needs: str = "") -> dict:
    return {
        "id": tid, "owner": owner, "status": status, "title": title,
        "needs": needs, "path": f"design/tasks/{tid}.md",
    }


class JobTableTests(unittest.TestCase):
    def test_missing_constitution_refuses_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            found = bot_status(root)
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["error"], "job-table-unusable")
            text = "\n".join(found.lines)
            self.assertIn("protocol/maintenance.md", text)
            self.assertIn("gameright setup starter", text)
            self.assertFalse((root / "design" / "bot-status.json").exists())

    def test_table_comes_from_the_tree_not_a_builtin_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "protocol/maintenance.md", CONSTITUTION)
            jobs, problem = read_job_table(root)
            self.assertEqual(problem, "")
            self.assertEqual([job_id for job_id, _g, _t in jobs],
                             ["size-sweep", "frobnicate"])
            self.assertEqual(jobs[1][1], "Every frob is nicated.")

    def test_unknown_job_reports_unmeasured_not_silence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "protocol/maintenance.md", CONSTITUTION)
            found = bot_status(root, dry_run=True)
            text = "\n".join(found.lines)
            self.assertIn("frobnicate: not measured", text)
            self.assertIn("no measurement", text)

    def test_job_without_a_goal_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "protocol/maintenance.md",
                "# Constitution\n\n```yaml\njobs:\n  size-sweep:\n"
                "    tools: [gameright prove file-cap]\n```\n",
            )
            found = bot_status(root)
            self.assertEqual(found.status, "FAIL")
            self.assertIn("no goal statement", "\n".join(found.lines))

    def test_constitution_without_a_data_block_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "protocol/maintenance.md", "# Constitution\n\nProse only.\n")
            found = bot_status(root)
            self.assertEqual(found.status, "FAIL")
            self.assertIn("no parseable job table", "\n".join(found.lines))
