import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import changelog as cl






ENTRY_MINOR_SHIP = "bump: minor\nship: yes\nkind: added\n\nA new thing landed.\n"


ENTRY_PATCH_QUIET = "bump: patch\nship: no\nkind: fixed\n\nA small internal fix.\n"


ENTRY_RESET = "bump: patch\nship: no\nkind: changed\nreset: 0.1.0\n\nThe version line restarts.\n"


CHANGELOG_TEXT = (
    "# Changelog\n"
    "\n"
    "Plain semver, this repo's own cadence.\n"
    "\n"
    "## 0.1.0 — 2026-12-07\n"
    "\n"
    "Foundation scaffold.\n"
)


# A Keep-a-Changelog-shaped file: bracketed version headings under an
# Unreleased section (issue #65's subject shape).
BRACKETED_CHANGELOG = (
    "# Changelog\n"
    "\n"
    "All notable changes to this project are documented here.\n"
    "\n"
    "## [Unreleased]\n"
    "\n"
    "## [0.3.0] - 2026-11-20\n"
    "\n"
    "The cockpit update.\n"
    "\n"
    "## [0.2.0] - 2026-10-01\n"
    "\n"
    "Earlier.\n"
)


def entry(name: str, text: str) -> cl.Entry:
    return cl.parse_entry(name, text)


def make_repo(root: Path, entries: dict[str, str] | None = None) -> Path:
    """A minimal tools-shaped tree: changelog, unreleased pool, versions."""
    unreleased = root / "changelog" / "unreleased"
    unreleased.mkdir(parents=True)
    (unreleased / ".gitkeep").write_text("", encoding="utf-8")
    (root / "CHANGELOG.md").write_text(CHANGELOG_TEXT, encoding="utf-8")
    package = root / "src" / "wdbtools"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text(
        '"""Tools."""\n\n__version__ = "0.1.0"\n', encoding="utf-8"
    )
    (root / "pyproject.toml").write_text(
        '[project]\nname = "wdbtools"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    for name, text in (entries or {}).items():
        (unreleased / name).write_text(text, encoding="utf-8")
    return root


def changeset(**overrides) -> cl.ChangeSet:
    cs = cl.ChangeSet(base=cl.Version(0, 1, 0), base_versions=[cl.Version(0, 1, 0)])
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


ENTRY_NAMED_RESET = (
    "bump: minor\nship: yes\nkind: changed\nreset: 0.3.5\n\n"
    "The releaser names 0.3.5.\n"
)


def named_release_changeset(**overrides) -> cl.ChangeSet:
    """The named-release shape (issue #1212): a release whose
    consumed entries carry a ``reset:`` declaration naming a
    version above the base — the standing mechanism by which a
    releaser-named version (issue #1192) reaches the check."""
    cs = changeset(
        base=cl.Version(0, 3, 4),
        base_versions=[cl.Version(0, 3, 4), cl.Version(0, 3, 3)],
        derivation="pooled",
        removed=[entry("0.3.5-named-release.md", ENTRY_NAMED_RESET)],
        changelog_changed=True,
        new_versions=[cl.Version(0, 3, 5), cl.Version(0, 3, 4)],
        version_file=cl.Version(0, 3, 5),
    )
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


def make_full_repo(root: Path, entries: dict[str, str] | None = None) -> Path:
    """make_repo plus subpackages: the shape the unified line must cover.

    alpha carries a pyproject and a ``__version__``; beta a pyproject
    only; gamma is a decoy — a dynamic-version pyproject and an
    ``__init__`` with no ``__version__`` — and must not be discovered.
    """
    make_repo(root, entries)
    alpha = root / "packages" / "alpha"
    (alpha / "src" / "alpha").mkdir(parents=True)
    (alpha / "pyproject.toml").write_text(
        '[project]\nname = "alpha"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    (alpha / "src" / "alpha" / "__init__.py").write_text(
        '__version__ = "0.1.0"\n', encoding="utf-8"
    )
    beta = root / "packages" / "beta"
    beta.mkdir(parents=True)
    (beta / "pyproject.toml").write_text(
        '[project]\nname = "beta"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    gamma = root / "packages" / "gamma"
    (gamma / "src" / "gamma").mkdir(parents=True)
    (gamma / "pyproject.toml").write_text(
        '[project]\nname = "gamma"\ndynamic = ["version"]\n', encoding="utf-8"
    )
    (gamma / "src" / "gamma" / "__init__.py").write_text(
        '"""No version here."""\n', encoding="utf-8"
    )
    return root


LEGACY_CHANGELOG = (
    "# Changelog\n"
    "\n"
    "## Unreleased\n"
    "\n"
    "- A new thing landed.\n"
    "  It spans two lines.\n"
    "\n"
    "## 0.1.0 — 2026-12-07\n"
    "\n"
    "Foundation scaffold.\n"
)


RESERVATIONS_TEXT = (
    "version: 0.4.0\n"
    "reason: Reserved for the handover\n"
    "condition: issue-closed 820\n"
    "condition: board-clear-except 820\n"
    "lift-issue: 1327\n"
)


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *args],
        check=True, capture_output=True, text=True,
    )


def make_reserved_repo(root: Path) -> Path:
    """A tools-shaped tree that reserves 0.4.0, on a git origin the
    guard can read a board from."""
    make_repo(root, {"0.2.0-guard.md": ENTRY_PATCH_QUIET})
    (root / "changelog" / "reservations").write_text(
        RESERVATIONS_TEXT, encoding="utf-8"
    )
    _git(root, "init", "-q")
    _git(root, "remote", "add", "origin",
         "https://github.com/ViraXVespa/GameRight.git")
    return root


def fake_board(*, state820="OPEN", open_numbers=(820, 1327), comments=()):
    """A stand-in for the gh seam: the board's evidence, keyed by
    the call's own shape."""
    def _fake(*args):
        if args[:2] == ("issue", "view") and args[-1] == "state":
            return {"state": state820 if args[2] == "820" else "OPEN"}
        if args[:2] == ("issue", "list"):
            return [{"number": n} for n in open_numbers]
        if args[:2] == ("issue", "view") and args[-1] == "comments":
            return {"comments": list(comments)}
        return None
    return _fake
