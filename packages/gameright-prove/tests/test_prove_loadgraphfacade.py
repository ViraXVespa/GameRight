from __future__ import annotations
import tempfile
import unittest
from pathlib import Path
from gameright.prove.loadgraph import load_graph


def _write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


class LoadGraphFacadeIndexTests(unittest.TestCase):
    def test_flat_siblings_linked_from_indexed_facade_pass(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write(
                root,
                "design/README.md",
                "# Design database\n\n"
                "## Topic map\n\n"
                "| When the work is about… | File |\n"
                "|---|---|\n"
                "| Core system | `core.md` |\n",
            )
            _write(
                root,
                "design/core.md",
                "# Core\n\nStatus: current plan\nRead when: core\nCode: packages/core\n\n"
                "| Job | Open |\n|---|---|\n"
                "| Registry | [core-registry.md](core-registry.md) |\n",
            )
            _write(
                root,
                "design/core-registry.md",
                "# Core registry\n\nStatus: current plan\nRead when: registry\n",
            )
            _write(
                root,
                "design/routes.yaml",
                "version: 1\n"
                "indexes:\n  topics: design/README.md\n"
                "doors:\n  core:\n    file: design/core.md\n"
                "    jobs:\n      registry: design/core-registry.md\n",
            )
            found = load_graph(root)
            self.assertEqual(found.status, "PASS", "\n".join(found.lines))

    def test_unlinked_flat_sibling_fails_index_agreement(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write(
                root,
                "design/README.md",
                "# Design database\n\n"
                "## Topic map\n\n"
                "| When the work is about… | File |\n"
                "|---|---|\n"
                "| Core system | `core.md` |\n",
            )
            _write(root, "design/core.md", "# Core\n\nStatus: current plan\n")
            _write(root, "design/core-orphan.md", "# Orphan\n\nStatus: current plan\n")
            _write(
                root,
                "design/routes.yaml",
                "version: 1\n"
                "indexes:\n  topics: design/README.md\n"
                "doors:\n  core:\n    file: design/core.md\n"
                "    jobs:\n      orphan: design/core-orphan.md\n",
            )
            found = load_graph(root)
            self.assertEqual(found.status, "FAIL")
            self.assertTrue(
                any("design/core-orphan.md" in line for line in found.lines),
                "\n".join(found.lines),
            )


if __name__ == "__main__":
    unittest.main()
