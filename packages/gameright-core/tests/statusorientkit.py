import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))







NOW = datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc)


CHANGELOG = "# Changelog\n\n## 0.3.2 — 2026-12-14\n\n- A shipped thing.\n"


LANDING = """checks:
  changelog:
    run: gameright doc changelog check
    fix: Add the entry this change owes.
  caps:
    run: gameright prove file-cap
    fix: Cut the file or bank the growth.
"""


RULESET = """checks:
  docs-size:
    limit: 8000
  file-cap:
  catalogs:
    classes: [drift, stale]
  gd-load:
    enabled: false
"""


CASES = """cases:
  first-case:
    kind: exit
  second-case:
    kind: result
"""


def entry(label: str, slug: str, bump: str = "patch", ship: str = "yes") -> tuple[str, str]:
    return (
        f"changelog/unreleased/{label}-{slug}.md",
        f"bump: {bump}\nship: {ship}\n\nThe {slug} summary.\n",
    )


def write_files(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def make_tree(files: dict[str, str]) -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    write_files(root, files)
    return tmp, root


def full_files() -> dict[str, str]:
    files = {
        "CHANGELOG.md": CHANGELOG,
        "changelog/mode": "mode: pooled\n",
        "design/landing.yaml": LANDING,
        "design/prove_rules.yaml": RULESET,
        "design/file-cap-baseline.json": '[{"path": "a.py", "bytes": 12000}]\n',
        "design/docs-baseline.json": (
            '[{"path": "CHANGELOG.md", "bytes": 480000},'
            ' {"path": "docs/x.md", "bytes": 9000}]\n'
        ),
        "design/prove_cases.yaml": CASES,
    }
    files.update(dict([entry("0.3.3", "alpha"), entry("0.3.3", "beta", ship="no")]))
    return files


RULINGS = (
    '{"id": "music-is-bitter", "text": "The dungeon music '
    'is Bitter.", "author": "Vira", "recorded": "2026-12-01", '
    '"source": "issue #743", "status": "standing", '
    '"paths": ["music/*"]}\n'
    '{"id": "not-yet", "text": "A proposed rule.", '
    '"author": "Vira", "recorded": "2026-12-02", '
    '"source": "issue #743", "status": "proposed", '
    '"paths": ["music/*"]}\n'
)
