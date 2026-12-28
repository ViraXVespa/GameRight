import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli, commitrender






PACKAGES = Path(__file__).resolve().parents[2]


def roadmap_yaml(title: str, status: str = "planned") -> str:
    return (
        "milestones:\n"
        '  M1: "The first milestone"\n'
        "\n"
        "items:\n"
        "  - id: first-piece\n"
        f"    title: {title}\n"
        "    milestone: M1\n"
        f"    status: {status}\n"
    )


README_WITH_MARKERS = "# Fixture\n\n<!-- roadmap:begin -->\n<!-- roadmap:end -->\n"


NOTES = "alpha\nbeta\ngamma\n"


def git(cwd, *args, check=True, env=None):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        env=env,
    )
    if check and proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc


def commit_all(cwd, message):
    git(cwd, "add", "-A")
    git(
        cwd,
        "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
        "commit", "-q", "-m", message,
    )


def render_roadmap(cwd):
    stream = io.StringIO()
    code = cli.main(
        ["doc", "roadmap", "render", "--root", str(cwd)],
        stream=stream,
        log_root=cwd,
    )
    if code != 0:
        raise AssertionError(f"roadmap render failed: {stream.getvalue()}")


class FixtureTree:
    """A fixture repo on branch main with the given files
    committed as its start."""

    def __init__(self, files):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name) / "work"
        self.work.mkdir(parents=True)
        git(self.work, "init", "-b", "main")
        for rel, text in files.items():
            path = self.work / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        commit_all(self.work, "Start")

    def close(self):
        self._tmp.cleanup()

    def hook_path(self):
        return self.work / ".git" / "hooks" / "pre-commit"

    def staged(self):
        return git(self.work, "diff", "--cached", "--name-only").stdout.split()

    def commit_count(self):
        return int(git(self.work, "rev-list", "--count", "HEAD").stdout.strip())


def plain_tree() -> FixtureTree:
    """The fixture tree without its render: the install
    tests judge the hook's install in a tree carrying the
    roadmap source, and the render belongs to the doc
    toolset — a core-only install (the package-independence
    suite) has no `doc roadmap` to render with, and the
    install must stand there too."""
    return FixtureTree(
        {
            "design/roadmap.yaml": roadmap_yaml("First piece"),
            "README.md": README_WITH_MARKERS,
            "notes.txt": NOTES,
        }
    )


def roadmap_tree() -> FixtureTree:
    tree = plain_tree()
    render_roadmap(tree.work)
    commit_all(tree.work, "Rendered")
    return tree


BASELINE_START = (
    json.dumps(
        [
            {
                "path": "src/big.py",
                "bytes": 150,
                "raises": [
                    {"from": None, "to": 150, "reason": "fixture start", "issue": "#1"}
                ],
            }
        ],
        indent=2,
    )
    + "\n"
)


def baselines_tree() -> FixtureTree:
    return FixtureTree(
        {
            "design/routes.yaml": (
                "code_roots: [src]\n"
                "file_types:\n"
                "  python:\n"
                "    extensions: [.py]\n"
                "    limit: 100\n"
                "    dupes: off\n"
            ),
            "src/big.py": "# " + "x" * 147 + "\n",
            "design/file-cap-baseline.json": BASELINE_START,
        }
    )
