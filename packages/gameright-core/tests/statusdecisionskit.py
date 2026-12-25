import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock
from gameright.core import definitions, mcp, statusdecisions, statuspacket
from gameright.core.statusdecisions import (
    parse_register,
    parse_stamp,
    run_cards,
    run_decisions_check,
    run_lag_check,
)






NOW = datetime(2026, 12, 13, 22, 0, 0, tzinfo=timezone.utc)


ISSUE_PATH = "repos/acme/widgets/issues/9"


COMMENTS_PATH = "repos/acme/widgets/issues/9/comments?per_page=100&page=1"


COMMENT_PATH = "repos/acme/widgets/issues/comments/42424242"


SOUND = """\
# Open Decisions — the register

## Open

- **The host-path question (GameRight #486).** Opened
  2026-12-10; awaits the Author's ruling on the general
  question.

## Decided 2026-12-13

- **The mode question (Vira, 2026-12-13): "Shadow
  first."** Settled in the main chat.
- **The widget question (acme/widgets#9).** Ruled
  2026-12-12 — the record stands at
  https://github.com/acme/widgets/issues/9#issuecomment-42424242.
"""


SOUND_GH = None  # built below, once fake_gh exists


def fake_gh(bodies):
    def _fake(*args):
        # args: ("api", "repos/acme/widgets/issues/9")
        return bodies.get(args[-1])

    return _fake


SOUND_GH = fake_gh(
    {
        COMMENT_PATH: {"body": "The ruling stands here."},
        ISSUE_PATH: {"state": "open", "body": "The widget question."},
        COMMENTS_PATH: [],
    }
)


def write_tree(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def run_register(text, gh=SOUND_GH, files=None):
    """(found, section) for a register written into a
    temp tree, the board seam patched for the run."""
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    write_tree(root, {"open-decisions.md": text, **(files or {})})
    with mock.patch.object(statusdecisions.fetch, "_gh_json", gh):
        found, section = run_decisions_check(
            root / "open-decisions.md", now=NOW, root=root
        )
    tmp.cleanup()
    return found, section


def defects_of(section):
    return [
        defect["kind"]
        for entry in section["entries"]
        for defect in entry["defects"]
    ]
