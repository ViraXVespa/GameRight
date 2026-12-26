from changelogmodeskit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import cli
from changelogmodeskit import MINOR, PATCH, changeset, entry, make_repo


class AssemblyTests(unittest.TestCase):
    def test_assemble_sequential_takes_the_named_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp), {"0.1.1-a.md": PATCH, "0.1.2-b.md": PATCH}
            )
            version, _ships, _count, _section = cl.assemble(
                root, "2026-12-11", version=cl.Version(0, 1, 2)
            )
            self.assertEqual(version, cl.Version(0, 1, 2))

    def test_assemble_pooled_takes_the_named_version_not_the_largest_bump(self):
        # Issue #1192: a pooled pool's largest bump derives 0.1.1,
        # but the releaser names 0.2.0 — the release assembles under
        # the name. The derivation stands as the `next` suggestion,
        # advice beside the name.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {"0.1.1-a.md": PATCH, "0.1.2-b.md": PATCH},
                mode="mode: pooled\n",
            )
            version, _ships, _count, section = cl.assemble(
                root, "2026-12-11", version=cl.Version(0, 2, 0)
            )
            self.assertEqual(version, cl.Version(0, 2, 0))
            self.assertIn("## [0.2.0] - 2026-12-11", section)


class HandlerTests(unittest.TestCase):
    def _next(self, root: Path) -> str:
        stream = io.StringIO()
        code = cli.main(["doc", "changelog", "next", "--root", str(root)], stream=stream)
        self.assertEqual(code, 0, stream.getvalue())
        return stream.getvalue()

    def test_next_reports_the_mode_and_the_chain_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-a.md": PATCH, "0.1.2-b.md": PATCH})
            out = self._next(root)
            self.assertIn("derivation: sequential", out)
            self.assertIn("derivation=sequential", out)
            self.assertIn("suggested next version: 0.1.2", out)

    def test_next_in_a_pooled_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {"0.1.1-a.md": PATCH, "0.1.2-b.md": PATCH},
                mode="mode: pooled\n",
            )
            out = self._next(root)
            self.assertIn("derivation=pooled", out)
            self.assertIn("suggested next version: 0.1.1", out)


class ScopeNamingTests(unittest.TestCase):
    """Issue #564: a sequential refusal names the pool its chain
    was read from — this tree's, or the base ref's — so the
    derivation's scope is stated at the point of use, never
    discovered per PR."""

    def _refusal(self, **overrides) -> str:
        standing = entry("0.2.0-a.md", MINOR)
        new = entry("0.2.0-b.md", MINOR)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[standing, new],
                base_pending=[standing],
                **overrides,
            )
        )
        self.assertFalse(verdict.ok)
        return "\n".join(verdict.problems)

    def test_refusal_without_a_base_ref_names_the_tree_pool(self):
        problems = self._refusal()
        self.assertIn("must be named 0.3.0-b.md", problems)
        self.assertIn("read from this tree's pool", problems)
        self.assertIn("--base-ref <ref>", problems)

    def test_refusal_with_a_base_ref_names_the_ref(self):
        problems = self._refusal(base_ref="origin/main")
        self.assertIn("must be named 0.3.0-b.md", problems)
        self.assertIn("read from origin/main", problems)
        self.assertIn("other unmerged branches", problems)


if __name__ == "__main__":
    unittest.main()
