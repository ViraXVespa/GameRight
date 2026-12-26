from mergeregenkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.mergeregen import (
    conflicted_paths,
    drive,
    install_driver,
    list_generated,
    resolve_merges,
    surface_generated,
)
from mergeregenkit import commit_all, git, merge


class BaselinesSurfaceTests(unittest.TestCase):
    """Issue #1567's specimen: a baselines conflict in a tree
    where only one of the surface's three declared baselines
    stands. The declared set carries all three; the absent
    ones are a normal state (a baseline exists only where
    its check runs), and staging must skip them rather than
    refuse the whole surface on their pathspecs."""

    CAP = "design/file-cap-baseline.json"
    ROUTES = (
        "code_roots: [src]\n"
        "file_types:\n"
        "  python:\n"
        "    extensions: [.py]\n"
        "    limit: 100\n"
    )

    def setUp(self):
        from gameright.core.registry import load_registry

        ids = {c.id for c in load_registry().commands()}
        if "prove baselines" not in ids:
            self.skipTest("prove toolset not installed in this environment")
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.work = Path(self._tmp.name) / "work"
        self.work.mkdir(parents=True)
        git(self.work, "init", "-b", "main")
        (self.work / "design").mkdir()
        (self.work / "design" / "routes.yaml").write_text(
            self.ROUTES, encoding="utf-8"
        )
        (self.work / "src").mkdir()
        self._size("src/big.py", 150)
        self._baseline(150, [])
        commit_all(self.work, "Start: big.py banked at 150")

    def _size(self, rel, count):
        (self.work / rel).write_text("x" * count, encoding="utf-8")

    def _baseline(self, size, raises):
        import json

        entry = {"path": "src/big.py", "bytes": size}
        if raises:
            entry["raises"] = raises
        (self.work / self.CAP).write_text(
            json.dumps([entry], indent=2) + "\n", encoding="utf-8"
        )

    def _branch(self, name, size):
        git(self.work, "checkout", "-q", "-b", name, "main")
        self._size("src/big.py", size)
        self._baseline(
            size,
            [
                {
                    "from": 150,
                    "to": size,
                    "reason": f"growth on {name}",
                    "issue": "#1567",
                }
            ],
        )
        commit_all(self.work, f"Branch {name}: big.py at {size}")
        git(self.work, "checkout", "-q", "main")

    def test_the_baselines_declaration_names_its_gate_read_set(self):
        # Issue #1956: the gate prices the derivation's read
        # set — the tree's code roots, design/, docs/ and
        # markdown — while the conflict caution stays
        # tree-wide.
        declared, problems = surface_generated(self.work)
        self.assertEqual(problems, [])
        surface = declared["baselines"]
        self.assertTrue(surface.tree_wide)
        self.assertEqual(
            surface.gate_sources,
            ("src/", "design/", "docs/", ".grok/skills/"),
        )

    def test_resolver_resolves_with_only_one_baseline_standing(self):
        self._branch("one", 200)
        self._branch("two", 180)
        git(self.work, "checkout", "-q", "one")
        proc = merge(self.work, "two")
        self.assertNotEqual(proc.returncode, 0)
        conflicts = conflicted_paths(self.work)
        self.assertIn(self.CAP, conflicts)
        self.assertIn("src/big.py", conflicts)
        # The tree never carried the surface's other baselines.
        self.assertFalse((self.work / "design/docs-baseline.json").exists())
        self.assertFalse(
            (self.work / "design/script-cap-baseline.json").exists()
        )

        # The person settles the source; the generated file
        # is the resolver's.
        self._size("src/big.py", 200)
        git(self.work, "add", "src/big.py")

        found = resolve_merges(self.work)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(conflicted_paths(self.work), {})
        import json

        standing = json.loads(
            (self.work / self.CAP).read_text(encoding="utf-8")
        )
        self.assertEqual(standing[0]["bytes"], 200)
        staged = git(self.work, "show", f":{self.CAP}").stdout
        self.assertEqual(json.loads(staged)[0]["bytes"], 200)


if __name__ == "__main__":
    unittest.main()
