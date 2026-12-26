import subprocess
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import changelog as cl






PATCH = "bump: patch\nship: no\nkind: fixed\n\nA small fix.\n"


PATCH_SHIP = "bump: patch\nship: yes\nkind: fixed\n\nA shipped fix.\n"


MINOR = "bump: minor\nship: yes\nkind: added\n\nA new thing.\n"


CHANGELOG_TEXT = "# Changelog\n\n## 0.1.0 — 2026-12-07\n\nFoundation.\n"


def entry(name: str, text: str) -> cl.Entry:
    return cl.parse_entry(name, text)


def changeset(**overrides) -> cl.ChangeSet:
    cs = cl.ChangeSet(base=cl.Version(0, 1, 0), base_versions=[cl.Version(0, 1, 0)])
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


def git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    )
    return proc.stdout


def make_git_repo(root: Path, mode: str | None = None) -> Path:
    """A committed sequential repo at base 0.1.0, on branch main,
    with a git identity configured (the landing step commits)."""
    unreleased = root / "changelog" / "unreleased"
    unreleased.mkdir(parents=True)
    (unreleased / ".gitkeep").write_text("", encoding="utf-8")
    (root / "CHANGELOG.md").write_text(CHANGELOG_TEXT, encoding="utf-8")
    package = root / "src" / "wdbtools"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text('__version__ = "0.1.0"\n', encoding="utf-8")
    (root / "pyproject.toml").write_text(
        '[project]\nname = "wdbtools"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    if mode is not None:
        (root / "changelog" / "mode").write_text(mode, encoding="utf-8")
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "fixture base")
    return root


def add_entry(root: Path, name: str, text: str, message: str) -> None:
    path = root / "changelog" / "unreleased" / name
    path.write_text(text, encoding="utf-8", newline="\n")
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)


def check_against(root: Path, base_ref: str) -> cl.Verdict:
    diff = git(root, "diff", "--name-status", f"{base_ref}...HEAD")
    return cl.check_changeset(cl.gather_changeset(root, diff, base_ref))
