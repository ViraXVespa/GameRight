"""Shared fixtures for the records-form moved-claim
specimens (issue #2840): a scratch git repo whose file-cap
baseline stands as decision records — a chained bank, an
in-change claim, a re-banking landing — so the change
judgement reads the same record shapes the live tree
carries, not the baseline file's older form."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot" / "src"))

from gameright.prove import baselinerecords  # noqa: E402
from gameright.prove.prove import file_cap  # noqa: E402


CAP = "design/file-cap-baseline.json"

ROUTES = (
    "code_roots: [src]\n"
    "file_types:\n"
    "  python:\n"
    "    extensions: [.py]\n"
    "    limit: 100000\n"
)

COMPONENT_ROUTES = ROUTES + (
    "file_components:\n"
    "  core:\n"
    "    paths: [src/*]\n"
)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sized(root: Path, rel: str, size: int) -> Path:
    return write(root, rel, "x" * size)


def record_file(root: Path, rec: dict) -> str:
    """Write one decision record under its own filename;
    returns the tree-relative path."""
    filename = baselinerecords.record_filename(rec)
    rel = f"{baselinerecords.records_dir_rel(CAP, root)}/{filename}"
    write(root, rel, json.dumps(rec, indent=2) + "\n")
    return rel


def bank(root: Path, entry: dict, key: dict) -> dict:
    """The standing chain's first record for an entry."""
    rec = {"baseline": CAP, "kind": "bank", "key": key,
           "after": [], "entry": entry}
    record_file(root, rec)
    return rec


def claim(root: Path, kind: str, entry: dict, key: dict) -> dict:
    """One claim — the decision with no "after"."""
    rec = {"baseline": CAP, "kind": kind, "key": key, "entry": entry}
    record_file(root, rec)
    return rec


def render(root: Path) -> None:
    """The materialised baseline file, rendered from the
    fold as the save renders it."""
    payload, _heads, problem = baselinerecords.fold_baseline(root, CAP)
    assert problem == "", problem
    write(root, CAP, json.dumps(payload, indent=2) + "\n")


def raise_rec(frm, to, reason, issue):
    return {"from": frm, "to": to, "reason": reason, "issue": issue}


class RecordsRepoTestsBase(unittest.TestCase):
    """A scratch repo on a main branch, records standing."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.email", "t@example.com")
        self._git("config", "user.name", "T")
        write(self.root, "design/routes.yaml", ROUTES)

    def _git(self, *args, check=True):
        run = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True, text=True,
        )
        if check and run.returncode != 0:
            raise AssertionError(
                f"git {' '.join(args)} failed: {run.stdout} {run.stderr}"
            )
        return run

    def _commit_all(self, message):
        self._git("add", "-A")
        self._git("commit", "-m", message)

    def _merge_up(self):
        """Merge main up into the branch. The materialised
        baseline is a render: where the two sides rendered
        it differently the merge conflicts on the render
        alone, and the resolution is the standing one —
        re-render from the record files the merge joined."""
        run = self._git("merge", "--no-ff", "-m", "merge up", "main",
                        check=False)
        if run.returncode != 0:
            render(self.root)
            self._git("add", "-A")
            self._git("commit", "--no-edit")

    def _judge(self):
        return file_cap(self.root, change_base="main")
