import subprocess
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import changelog as cl






PATCH = "bump: patch\nship: no\nkind: fixed\n\nA small fix.\n"


MINOR = "bump: minor\nship: yes\nkind: added\n\nA new thing.\n"


# Entries as written before the kind: header existed (issue #850):
# the previous rules' corpus, standing in consumer pools still.
KINDLESS_PATCH = "bump: patch\nship: no\n\nA small fix.\n"


KINDLESS_MINOR = "bump: minor\nship: yes\n\nA new thing.\n"


CHANGELOG_TEXT = "# Changelog\n\n## 0.1.0 — 2026-12-07\n\nFoundation.\n"


RELEASE_CHANGELOG = (
    "# Changelog\n\n## 0.1.2 — 2026-12-16\n\n"
    "- A small fix.\n- Another fix.\n\n"
    "## 0.1.0 — 2026-12-07\n\nFoundation.\n"
)


def git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    )
    return proc.stdout


def make_git_repo(
    root: Path,
    entries=None,
    mode: str | None = None,
    entries_decl: str | None = None,
) -> Path:
    """A committed repo at base 0.1.0 on branch main, with the
    given standing pool and derivation mode."""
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
    for name, text in (entries or {}).items():
        (unreleased / name).write_text(text, encoding="utf-8")
    if mode is not None:
        (root / "changelog" / "mode").write_text(mode, encoding="utf-8")
    if entries_decl is not None:
        (root / "changelog" / "entries").write_text(
            entries_decl, encoding="utf-8"
        )
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "fixture base")
    return root


def branch_change(root: Path, change) -> None:
    """Run ``change(root)`` on a branch off main and commit it —
    the shape a PR's diff takes when the gather reads it."""
    git(root, "checkout", "-q", "-b", "change")
    change(root)
    git(root, "add", "-A")
    git(root, "commit", "-qm", "the change")


def check_against(root: Path, base_ref: str = "main") -> cl.Verdict:
    diff = git(root, "diff", "--name-status", f"{base_ref}...HEAD")
    return cl.check_changeset(cl.gather_changeset(root, diff, base_ref))


def write_entry(root: Path, name: str, text: str) -> None:
    (root / "changelog" / "unreleased" / name).write_text(text, encoding="utf-8")


def stamp_release(root: Path, version: str, changelog_text: str) -> None:
    (root / "CHANGELOG.md").write_text(changelog_text, encoding="utf-8")
    (root / "pyproject.toml").write_text(
        f'[project]\nname = "wdbtools"\nversion = "{version}"\n',
        encoding="utf-8",
    )
    (root / "src" / "wdbtools" / "__init__.py").write_text(
        f'__version__ = "{version}"\n', encoding="utf-8"
    )


NAMED_RESET = (
    "bump: minor\nship: yes\nkind: changed\nreset: 0.2.0\n\n"
    "The releaser names 0.2.0.\n"
)


RELEASE_020_CHANGELOG = (
    "# Changelog\n\n## 0.2.0 — 2026-12-18\n\n"
    "- A new thing.\n\n"
    "## 0.1.0 — 2026-12-07\n\nFoundation.\n"
)
