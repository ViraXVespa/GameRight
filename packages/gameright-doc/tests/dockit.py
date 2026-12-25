"""Doc group tests: patch safety, task lifecycle, tunables rows, CLI dispatch.

The write paths are the point: every refusal case asserts the target
file is byte-for-byte unchanged afterwards — a patch tool that writes
on a refused edit is worse than no patch tool.
"""

import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.doc.patch import build_patch
from gameright.doc.tasks import build_task
from gameright.doc.tunables import build_tunable






DOC = "# Doc\n\nRead when: old text\n\nhello world\nsecond line\n"


CRLF_DOC = "# Doc\r\n\r\nhello world\r\n"


TUNABLES = (
    "# Tunables\n\n## Camera\n\n"
    "| Key | Live | Note |\n|-----|------|------|\n"
    "| `CAM_PITCH` | -58 | pitch |\n"
    "| `ZOOM_MIN` / `ZOOM_MAX` | 1.0 / 4.0 | zoom |\n\n"
    "## Motion\n\n"
    "| Key | Live | Note |\n|-----|------|------|\n"
    "| `move_speed` | 4.2 | walk |\n"
)


TUNABLES_COMBAT = (
    "# Combat tunables\n\n## Weapons\n\n"
    "| Key | Live | Note |\n|-----|------|------|\n"
    "| `axe_damage` | 12 | axe |\n"
)


TASKS_README = (
    "# Tasks\n\n<!-- tasks:begin -->\n(no open tasks)\n<!-- tasks:end -->\n"
)


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel: str, text: str, *, bom: bool = False) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        data = text.encode("utf-8")
        path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + data)
        return path

    def read(self, rel: str) -> bytes:
        return (self.root / rel).read_bytes()


class PatchCase(TreeCase):
    def patch(self, action, **opts):
        opts.setdefault("file", "design/a.md")
        return build_patch(self.root, action, opts)


class TaskCase(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/tasks/README.md", TASKS_README)

    def task(self, action, **opts):
        return build_task(self.root, action, opts)

    def new_task(self, tid="first-task", **kw):
        opts = {
            "id": tid, "owner": "web", "title": "First task",
            "done_when": "the tests pass", "resume": "read the task file",
        }
        opts.update(kw)
        return self.task("new", **opts)


class TunableCase(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/tunables.md", TUNABLES)
        self.write("design/tunables-combat.md", TUNABLES_COMBAT)

    def tunable(self, action, **opts):
        return build_tunable(self.root, action, opts)
