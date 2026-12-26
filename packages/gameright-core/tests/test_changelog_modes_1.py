from changelogmodeskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from changelogmodeskit import MINOR, PATCH, changeset, entry, make_repo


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
