import io
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli, generategate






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
    committed as its start, its roadmap rendered and
    committed over them."""

    def __init__(self, files):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name) / "work"
        self.work.mkdir(parents=True)
        git(self.work, "init", "-b", "main")
        git(self.work, "config", "user.name", "Fixture")
        git(self.work, "config", "user.email", "fixture@localhost")
        for rel, text in files.items():
            path = self.work / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        commit_all(self.work, "Start")
        render_roadmap(self.work)
        commit_all(self.work, "Rendered")

    def close(self):
        self._tmp.cleanup()

    def staged(self):
        return git(self.work, "diff", "--cached", "--name-only").stdout.split()


def roadmap_tree() -> FixtureTree:
    return FixtureTree(
        {
            "design/roadmap.yaml": roadmap_yaml("First piece"),
            "README.md": README_WITH_MARKERS,
            "notes.txt": NOTES,
        }
    )


import json


class PlainTree:
    """A fixture repo on branch main with the given files
    committed as its start — no render run over them (the
    baselines fixture's form: its surface's banked start
    stands in the files themselves)."""

    def __init__(self, files):
        self._tmp = tempfile.TemporaryDirectory()
        self.work = Path(self._tmp.name) / "work"
        self.work.mkdir(parents=True)
        git(self.work, "init", "-b", "main")
        git(self.work, "config", "user.name", "Fixture")
        git(self.work, "config", "user.email", "fixture@localhost")
        for rel, text in files.items():
            path = self.work / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        commit_all(self.work, "Start")

    def close(self):
        self._tmp.cleanup()

    def staged(self):
        return git(self.work, "diff", "--cached", "--name-only").stdout.split()


BASELINE_ROUTES = (
    "code_roots: [src]\n"
    "file_types:\n"
    "  python:\n"
    "    extensions: [.py]\n"
    "    limit: 100\n"
    "    dupes: off\n"
)


def baseline_json(size, raises):
    return json.dumps(
        [{"path": "src/big.py", "bytes": size, "raises": raises}],
        indent=2,
    ) + "\n"


BASELINE_START = baseline_json(
    150,
    [{"from": None, "to": 150, "reason": "fixture start", "issue": "#1"}],
)


# The baselines fixture's drift form: the measured file
# shrinks below its banked size. A re-bank downward is the
# derivation's own to make — baselines only ever move down
# without a recorded raise — so a shrink stands as drift
# the remake cures, where growth would refuse without a
# deliberate raise recorded in the same save. (The roadmap
# carried the drift role before GR #2027 moved it to the
# merge.)
BASELINE_RAISED = BASELINE_START


def baselines_tree(baseline=BASELINE_START) -> PlainTree:
    """The baselines fixture: big.py banked at 150."""
    return PlainTree(
        {
            "design/routes.yaml": BASELINE_ROUTES,
            "src/big.py": "# " + "x" * 147 + "\n",
            "design/file-cap-baseline.json": baseline,
        }
    )


def grow_big_py(work, size):
    (work / "src" / "big.py").write_text(
        "# " + "x" * (size - 3) + "\n", encoding="utf-8", newline="\n"
    )


class RemoteFixture:
    """A bare repo standing as origin, a seed clone that
    advances its main, and a seat clone working on its own
    branch — the shape a seat's pull composes against."""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.origin = base / "origin.git"
        git(base, "init", "--bare", "-b", "main", str(self.origin))
        self.seed = base / "seed"
        self.seed.mkdir()
        git(self.seed, "init", "-b", "main")
        git(self.seed, "config", "user.name", "Fixture")
        git(self.seed, "config", "user.email", "fixture@localhost")
        for rel, text in {
            "design/roadmap.yaml": roadmap_yaml("First piece"),
            "README.md": README_WITH_MARKERS,
            "notes.txt": NOTES,
        }.items():
            path = self.seed / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        commit_all(self.seed, "Start")
        render_roadmap(self.seed)
        commit_all(self.seed, "Rendered")
        git(self.seed, "remote", "add", "origin", str(self.origin))
        git(self.seed, "push", "-q", "origin", "main")
        self.seat = base / "seat"
        git(base, "clone", "-q", str(self.origin), str(self.seat))
        git(self.seat, "config", "user.name", "Fixture")
        git(self.seat, "config", "user.email", "fixture@localhost")
        git(self.seat, "switch", "-q", "-c", "seat/work")

    def close(self):
        self._tmp.cleanup()

    def advance_main(self, rel: str, text: str, message: str = "Advance"):
        (self.seed / rel).write_text(text, encoding="utf-8", newline="\n")
        commit_all(self.seed, message)
        git(self.seed, "push", "-q", "origin", "main")


SHOWCASE_SCRIPT = '''
import argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    args = parser.parse_args()
    root = Path(args.root)
    site = root / "site"
    site.mkdir(parents=True, exist_ok=True)
    banner = (root / "tools" / "showcase" / "banner.txt").read_text(
        encoding="utf-8"
    )
    (site / "index.html").write_text(banner, encoding="utf-8", newline="\\n")

if __name__ == "__main__":
    main()
'''
