"""Prove file-cap tests (issue #101): the file_types config parser,
the per-type cap builder, and the prove umbrella's selection.

file-cap is the generic surface beside the Godot toolset's
script-cap: a tree declares its file types (name, extensions, an
independent limit per type) in design/routes.yaml, and the check
caps those types' files under the tree's code roots. script-cap's
own tests live with the Godot toolset; these cover the generic
half only."""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.core.contract import format_result
from gameright.core.found import FILE_CAP_BYTES, file_types
from gameright.prove.prove import file_cap, prove_diff


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sized(root: Path, rel: str, size: int) -> Path:
    return write(root, rel, "x" * size)


def filesystem_is_case_sensitive() -> bool:
    """True when two names differing only by case can stand
    side by side on this host's filesystem — probed from the
    filesystem itself, not inferred from the platform's name
    (the property is the filesystem's, not the OS's)."""
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "CaseProbe.txt").write_text("x", encoding="utf-8")
        return not Path(tmp, "caseprobe.txt").exists()


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *argv], check=True, capture_output=True, text=True
    )


PY_ROUTES = (
    "code_roots: [src]\n"
    "file_types:\n"
    "  python:\n"
    "    extensions: [.py]\n"
    "    limit: 100\n"
)


class FileCapTestsBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)


class FileCapBaselineTestsBase(unittest.TestCase):
    """Issue #283: the size baseline — the warnscan ratchet for
    file-cap. Standing debt recorded in design/file-cap-baseline.json
    stands; new, grown, or stale entries fail; the OVER rows and
    the over count never change, so consumers of the rows (the
    bot-status punch list) see the whole debt either way."""
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)
    def _save(self, **kwargs) -> None:
        found = file_cap(
            self.root, save_baseline="design/file-cap-baseline.json", **kwargs
        )
        self.assertEqual(found.status, "PASS", found.lines)
    DUPE_ROUTES = (
        "code_roots: [src]\n"
        "file_types:\n"
        "  python:\n"
        "    extensions: [.py]\n"
        "    limit: 100\n"
        "    dupes: roots\n"
    )
    def _dupe_tree(self) -> None:
        write(self.root, "design/routes.yaml", self.DUPE_ROUTES)
        sized(self.root, "src/a/same.py", 50)
        sized(self.root, "src/b/same.py", 50)
    def _records(self) -> list:
        return json.loads(
            (self.root / "design/file-cap-baseline.json").read_text(
                encoding="utf-8"
            )
        )


class FileCapRaiseRatchetTestsBase(unittest.TestCase):
    """Issue #472: the re-save enforces the ratchet's never-up
    half. A raise (or a new entry) is refused in plain words
    unless the save carries the allowance, which records itself
    on the entry it authorises; the base check judges the
    standing baseline against a git ref."""
    BASELINE = "design/file-cap-baseline.json"
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)
    def _save(self, **kwargs):
        return file_cap(self.root, save_baseline=self.BASELINE, **kwargs)
    def _records(self) -> list:
        return json.loads(
            (self.root / self.BASELINE).read_text(encoding="utf-8")
        )
    def _baseline_text(self) -> str:
        return (self.root / self.BASELINE).read_text(encoding="utf-8")
    def _git_tree(self) -> None:
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
    def _commit_all(self, message: str) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", message)
    def _write_baseline(self, records: list) -> None:
        write(
            self.root,
            self.BASELINE,
            json.dumps(records, indent=2) + "\n",
        )



from filecapbasekit import *  # noqa: F401,F403
