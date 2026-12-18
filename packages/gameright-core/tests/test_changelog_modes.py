"""Changelog derivation modes (issue #390): sequential by default,
pooled by declaration — derivation, the entry-name check, migration,
and assembly in both modes."""
import io
import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import changelog as cl
from gameright.core import cli

PATCH = "bump: patch\nship: no\nkind: fixed\n\nA small fix.\n"
MINOR = "bump: minor\nship: yes\nkind: added\n\nA new thing.\n"
CHANGELOG_TEXT = "# Changelog\n\n## 0.1.0 — 2026-12-07\n\nFoundation.\n"


def entry(name: str, text: str) -> cl.Entry:
    return cl.parse_entry(name, text)


def make_repo(root: Path, entries=None, mode: str | None = None) -> Path:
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
    return root


def changeset(**overrides) -> cl.ChangeSet:
    cs = cl.ChangeSet(base=cl.Version(0, 1, 0), base_versions=[cl.Version(0, 1, 0)])
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


class DeclarationTests(unittest.TestCase):
    def test_absent_declaration_is_sequential(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp))
            self.assertEqual(cl.read_mode(root / "changelog"), ("sequential", None))

    def test_pooled_declaration_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), mode="# our choice\nmode: pooled\n")
            self.assertEqual(cl.read_mode(root / "changelog"), ("pooled", None))

    def test_malformed_declarations_are_problems(self):
        for text in ("mode: sideways\n", "pooled\n", "", "mode: pooled\nmode: pooled\n"):
            with tempfile.TemporaryDirectory() as tmp:
                root = make_repo(Path(tmp), mode=text)
                mode, problem = cl.read_mode(root / "changelog")
                self.assertEqual(mode, "sequential")
                self.assertIsNotNone(problem, text)
                self.assertIn("changelog/mode", problem)


class EntriesDeclarationTests(unittest.TestCase):
    """Issue #1216: the entries requirement's declaration —
    ``changelog/entries``, the mode declaration's grammar and
    discipline, read by ``read_entries_toggle``. Absence stands
    on; a malformed file is a problem with the requirement
    standing, never a silent fall back to either state."""

    def _read(self, root: Path, text: str | None):
        if text is not None:
            (root / "changelog" / "entries").write_text(text, encoding="utf-8")
        return cl.read_entries_toggle(root / "changelog")

    def test_absent_declaration_stands_on(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp))
            self.assertEqual(self._read(root, None), (True, None))

    def test_on_and_off_declarations_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp))
            self.assertEqual(self._read(root, "entries: on\n"), (True, None))
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp))
            self.assertEqual(
                self._read(root, "# our choice\n\nentries: off\n"),
                (False, None),
            )

    def test_malformed_declarations_are_problems_with_the_requirement_on(self):
        for text in (
            "entries: sideways\n",
            "off\n",
            "",
            "entries: off\nentries: off\n",
            "mode: pooled\n",
        ):
            with tempfile.TemporaryDirectory() as tmp:
                root = make_repo(Path(tmp))
                required, problem = self._read(root, text)
                self.assertTrue(required, text)
                self.assertIsNotNone(problem, text)
                self.assertIn("changelog/entries", problem)

    def test_the_toggle_leaves_the_mode_declaration_alone(self):
        # The two declarations are separate files: a tree may
        # stand pooled and off at once, each read by its own
        # reader, neither file's grammar carrying the other.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), mode="mode: pooled\n")
            self.assertEqual(self._read(root, "entries: off\n"), (False, None))
            self.assertEqual(cl.read_mode(root / "changelog"), ("pooled", None))


class DerivationTests(unittest.TestCase):
    def test_pooled_takes_the_largest_bump(self):
        pool = [entry("0.1.1-a.md", PATCH), entry("0.2.0-b.md", MINOR)]
        base = cl.Version(0, 1, 0)
        self.assertEqual(cl.derive_version(base, pool, "pooled"), cl.Version(0, 2, 0))

    def test_sequential_takes_the_chain_end(self):
        # The discriminating pool: two patch steps chain to 0.1.2,
        # where pooled derivation of the same pool gives 0.1.1.
        pool = [entry("0.1.1-a.md", PATCH), entry("0.1.2-b.md", PATCH)]
        base = cl.Version(0, 1, 0)
        self.assertEqual(cl.derive_version(base, pool, "sequential"), cl.Version(0, 1, 2))
        self.assertEqual(cl.derive_version(base, pool, "pooled"), cl.Version(0, 1, 1))

    def test_empty_pool_derives_none_in_both_modes(self):
        base = cl.Version(0, 1, 0)
        self.assertIsNone(cl.derive_version(base, [], "sequential"))
        self.assertIsNone(cl.derive_version(base, [], "pooled"))


class NameCheckTests(unittest.TestCase):
    def test_first_entry_chains_from_the_base(self):
        new = entry("0.1.1-a.md", PATCH)
        verdict = cl.check_changeset(
            changeset(touched=[new], added_names={new.name}, pending=[new])
        )
        self.assertTrue(verdict.ok, verdict.problems)

    def test_next_step_after_a_standing_entry_passes(self):
        standing = entry("0.2.0-a.md", MINOR)
        new = entry("0.2.1-b.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[standing, new],
                base_pending=[standing],
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.version, cl.Version(0, 2, 1))

    def test_pooled_style_name_refuses_naming_the_expected_name(self):
        standing = entry("0.2.0-a.md", MINOR)
        new = entry("0.2.0-b.md", MINOR)  # the pooled habit: same label again
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[standing, new],
                base_pending=[standing],
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("must be named 0.3.0-b.md" in p for p in verdict.problems),
            verdict.problems,
        )

    def test_the_same_name_passes_in_a_pooled_repo(self):
        standing = entry("0.2.0-a.md", MINOR)
        new = entry("0.2.0-b.md", MINOR)
        verdict = cl.check_changeset(
            changeset(
                derivation="pooled",
                touched=[new],
                added_names={new.name},
                pending=[standing, new],
                base_pending=[standing],
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)

    def test_sequential_release_named_at_the_chain_end_ok(self):
        consumed = [entry("0.1.1-a.md", PATCH), entry("0.1.2-b.md", PATCH)]
        verdict = cl.check_changeset(
            changeset(
                removed=consumed,
                changelog_changed=True,
                new_versions=[cl.Version(0, 1, 2), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 1, 2),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.version, cl.Version(0, 1, 2))


class MigrationTests(unittest.TestCase):
    def test_first_sequential_entry_chains_from_the_pooled_pool(self):
        # A pooled-era pool: both labels name the one derived version.
        # The chain starts there — nothing is renamed — so the first
        # sequential patch entry is 0.2.1, and 0.2.0 again refuses.
        pool = {"0.2.0-a.md": MINOR, "0.2.0-b.md": PATCH}
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {**pool, "0.2.1-c.md": PATCH})
            cs = cl.gather_changeset(root, "A\tchangelog/unreleased/0.2.1-c.md\n", None)
            verdict = cl.check_changeset(cs)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.version, cl.Version(0, 2, 1))
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {**pool, "0.2.0-c.md": PATCH})
            cs = cl.gather_changeset(root, "A\tchangelog/unreleased/0.2.0-c.md\n", None)
            verdict = cl.check_changeset(cs)
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any("must be named 0.2.1-c.md" in p for p in verdict.problems),
                verdict.problems,
            )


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
