import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))







TODAY = "2026-12-15"


def record(**overrides) -> dict:
    base = {
        "id": "r-one",
        "text": "The dungeon music is Bitter.",
        "author": "Vira",
        "recorded": "2026-12-01",
        "source": "issue #743",
        "status": "standing",
        "paths": ["music/*"],
    }
    base.update(overrides)
    return base


def make_tree(records) -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    if records is not None:
        path = root / "design" / "rulings.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(records, str):
            path.write_text(records, encoding="utf-8")
        else:
            path.write_text(
                "".join(
                    json.dumps(r) + "\n" for r in records
                ),
                encoding="utf-8",
            )
    return tmp, root


def git(root: Path, *args: str, when: str | None = None) -> None:
    env = dict(os.environ)
    env["GIT_AUTHOR_NAME"] = "Test"
    env["GIT_AUTHOR_EMAIL"] = "test@example.invalid"
    env["GIT_COMMITTER_NAME"] = "Test"
    env["GIT_COMMITTER_EMAIL"] = "test@example.invalid"
    if when:
        env["GIT_AUTHOR_DATE"] = f"{when}T12:00:00Z"
        env["GIT_COMMITTER_DATE"] = f"{when}T12:00:00Z"
    subprocess.run(
        ["git", "-C", str(root), *args],
        env=env,
        check=True,
        capture_output=True,
    )
