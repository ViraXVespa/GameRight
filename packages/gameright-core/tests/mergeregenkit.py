import io
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli, mergeregen






def roadmap_yaml(title: str) -> str:
    return (
        "milestones:\n"
        '  M1: "The first milestone"\n'
        "\n"
        "items:\n"
        "  - id: first-piece\n"
        f"    title: {title}\n"
        "    milestone: M1\n"
        "    status: planned\n"
    )


README_WITH_MARKERS = "# Fixture\n\n<!-- roadmap:begin -->\n<!-- roadmap:end -->\n"


NOTES = "alpha\nbeta\ngamma\n"


def git(cwd, *args, check=True):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True
    )
    if check and proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc


def merge(cwd, branch):
    proc = subprocess.run(
        [
            "git", "-C", str(cwd),
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "merge", "--no-edit", branch,
        ],
        capture_output=True,
        text=True,
    )
    return proc


def commit_all(cwd, message):
    git(cwd, "add", "-A")
    git(
        cwd,
        "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
        "commit", "-q", "-m", message,
    )


def render(cwd):
    stream = io.StringIO()
    code = cli.main(
        ["doc", "roadmap", "render", "--root", str(cwd)],
        stream=stream,
        log_root=cwd,
    )
    if code != 0:
        raise AssertionError(f"roadmap render failed: {stream.getvalue()}")


class MergeTree:
    """A fixture repo whose ROADMAP.md is generated, with two
    branches that both re-render it from conflicting sources."""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name) / "work"
        self.work.mkdir(parents=True)
        git(self.work, "init", "-b", "main")
        (self.work / "design").mkdir()
        (self.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("First piece"), encoding="utf-8"
        )
        (self.work / "README.md").write_text(README_WITH_MARKERS, encoding="utf-8")
        (self.work / "notes.txt").write_text(NOTES, encoding="utf-8")
        commit_all(self.work, "Start")
        render(self.work)
        commit_all(self.work, "Rendered")

    def close(self):
        self._tmp.cleanup()

    def branch(self, name, title, notes_first_line):
        git(self.work, "checkout", "-q", "-b", name, "main")
        (self.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml(title), encoding="utf-8"
        )
        notes = (self.work / "notes.txt").read_text(encoding="utf-8")
        (self.work / "notes.txt").write_text(
            notes.replace("alpha", notes_first_line), encoding="utf-8"
        )
        render(self.work)
        commit_all(self.work, f"Branch {name}")
        git(self.work, "checkout", "-q", "main")

    def stop_merge(self, ours="one", theirs="two"):
        self.branch(ours, "First piece, renamed", "alpha one")
        self.branch(theirs, "First piece, retitled", "alpha two")
        git(self.work, "checkout", "-q", ours)
        return merge(self.work, theirs)
