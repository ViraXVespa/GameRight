import io
import os
import subprocess
from datetime import date
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import changelog as cl
from gameright.core import cli






PATCH = "bump: patch\nship: yes\nkind: fixed\n\nA change.\n"


PATCH_INTERNAL = "bump: patch\nship: no\nkind: fixed\n\nAn internal change.\n"


MINOR = "bump: minor\nship: yes\nkind: added\n\nA bigger change.\n"


CHANGELOG_TEXT = "# Changelog\n\n## 0.2.0 — 2026-12-08\n\nFoundation.\n"


EPOCH = date(2026, 12, 8)  # a Monday; week 1 runs Dec 8–14


WEEK3 = date(2026, 12, 25)  # week 3 runs Dec 22–28


# A standing weekly pool: two landings in week 1, one in week 2.
STANDING = [
    ("0.1.1-a.md", PATCH),
    ("0.1.2-b.md", PATCH),
    ("0.2.1-c.md", MINOR),
]


def entry(name: str, text: str) -> cl.Entry:
    return cl.parse_entry(name, text)


def changeset(**overrides) -> cl.ChangeSet:
    cs = cl.ChangeSet(
        base=cl.Version(0, 2, 0),
        base_versions=[cl.Version(0, 2, 0)],
        derivation="weekly",
        epoch=EPOCH,
        today=WEEK3,
    )
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


def git(root: Path, *args: str, env: dict | None = None) -> str:
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True, capture_output=True, text=True, env=full_env,
    )
    return proc.stdout


def dated(day: str) -> dict:
    stamp = f"{day}T10:00:00-06:00"
    return {"GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}


def make_weekly_repo(root: Path, standing=STANDING) -> Path:
    """A committed weekly repo: the mode and epoch declared, the
    changelog standing at 0.2.0, the standing pool on main, a git
    identity configured (the landing step commits)."""
    unreleased = root / "changelog" / "unreleased"
    unreleased.mkdir(parents=True)
    (unreleased / ".gitkeep").write_text("", encoding="utf-8")
    (root / "changelog" / "mode").write_text(
        "mode: weekly\n", encoding="utf-8"
    )
    (root / "changelog" / "epoch").write_text(
        "epoch: 2026-12-08\n", encoding="utf-8"
    )
    (root / "CHANGELOG.md").write_text(CHANGELOG_TEXT, encoding="utf-8")
    (root / "pyproject.toml").write_text(
        '[project]\nname = "ddtools"\nversion = "0.2.0"\n',
        encoding="utf-8",
    )
    for name, text in standing:
        (unreleased / name).write_text(text, encoding="utf-8", newline="\n")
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


def local_check(root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(
        ["doc", "changelog", "check", "--root", str(root)], stream=stream
    )
    return code, stream.getvalue()
