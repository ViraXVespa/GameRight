from depskit import *  # noqa: F401,F403
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import cli, deps
from depskit import CARRIED_GIT_TEXT, CORE_TEXT, PLANT_TEXT, PYTHON_ONLY_TEXT, _FakeCtx, _RootedCtx


class HandlerScopeTests(unittest.TestCase):
    def test_empty_universe_is_info_never_a_vacuous_pass(self):
        # Issue #64's rule: nothing applicable to check is an INFO in
        # plain words, not a green PASS over an empty universe.
        ctx = _FakeCtx()
        with mock.patch.object(deps, "load_manifests", return_value=[]):
            status, fields = deps.deps(ctx)
        self.assertEqual(status, "INFO")
        self.assertEqual(fields["checked"], 0)
        self.assertTrue(any("nothing to check" in line for line in ctx.out.lines))

    def test_unreadable_manifest_is_a_fail(self):
        ctx = _FakeCtx()
        with mock.patch.object(
            deps, "load_manifests", side_effect=ValueError("boom")
        ):
            status, fields = deps.deps(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields, {"manifest": "unreadable"})


class CarriedSourceTests(unittest.TestCase):
    """The carried manifest's source resolution (issue #856): the
    tree the command runs in contributes its own deps.toml to the
    source set, unless the aggregate already carries that file."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

    def tree(self, text: str | None) -> Path:
        root = self.base / f"tree-{len(list(self.base.iterdir()))}"
        root.mkdir()
        if text is not None:
            (root / deps.MANIFEST_NAME).write_text(text, encoding="utf-8")
        return root

    def test_root_arg_names_the_carried_manifest(self):
        root = self.tree(PLANT_TEXT)
        found = deps._carried_source(_RootedCtx(str(root)), [])
        self.assertEqual(
            (found[0], found[1].resolve()),
            (deps.CARRIED_OWNER, (root / deps.MANIFEST_NAME).resolve()),
        )

    def test_root_arg_without_a_manifest_contributes_nothing(self):
        root = self.tree(None)
        self.assertIsNone(deps._carried_source(_RootedCtx(str(root)), []))

    def test_root_arg_naming_no_directory_refuses_in_plain_words(self):
        with self.assertRaises(ValueError) as caught:
            deps._carried_source(
                _RootedCtx(str(self.base / "no-such-tree")), []
            )
        self.assertIn("not a directory", str(caught.exception))

    def test_a_manifest_already_in_the_aggregate_is_not_a_second_source(self):
        # The standing case: run inside a gameright checkout, the
        # tree's deps.toml IS core's own manifest — already judged
        # under its own owner, never re-judged as a carried one.
        root = self.tree(PLANT_TEXT)
        carried = root / deps.MANIFEST_NAME
        self.assertIsNone(
            deps._carried_source(
                _RootedCtx(str(root)), [(deps.CORE_OWNER, carried)]
            )
        )

    def test_deps_sources_appends_the_carried_manifest(self):
        root = self.tree(PLANT_TEXT)
        fixture = (deps.CORE_OWNER, self.base / "core.toml")
        with mock.patch.object(
            deps, "manifest_sources", return_value=[fixture]
        ):
            sources = deps.deps_sources(_RootedCtx(str(root)))
        self.assertEqual(sources[0], fixture)
        self.assertEqual(sources[1][0], deps.CARRIED_OWNER)
        self.assertEqual(
            sources[1][1].resolve(),
            (root / deps.MANIFEST_NAME).resolve(),
        )


class CarriedHandlerTests(unittest.TestCase):
    """The command judging a carried manifest (issue #856's plant,
    as tests): the file setup ci detects and the DEPS_NOTE points
    at prove deps for is finally in the check's universe."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.aggregate = self.base / "aggregate.toml"
        self.aggregate.write_text(PYTHON_ONLY_TEXT, encoding="utf-8")
        self._sources = mock.patch.object(
            deps,
            "manifest_sources",
            return_value=[(deps.CORE_OWNER, self.aggregate)],
        )
        self._sources.start()
        self.addCleanup(self._sources.stop)

    def tree(self, text: str) -> Path:
        root = self.base / f"tree-{len(list(self.base.iterdir()))}"
        root.mkdir()
        (root / deps.MANIFEST_NAME).write_text(text, encoding="utf-8")
        return root

    def test_the_plant_fails_by_name(self):
        # The issue's plant: a carried deps.toml declaring a
        # required program that does not exist. Before the fix the
        # command answered PASS over the toolsets' universe alone,
        # the planted dep nowhere in the report.
        root = self.tree(PLANT_TEXT)
        ctx = _RootedCtx(str(root))
        status, fields = deps.deps(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["checked"], 2)
        self.assertEqual(fields["missing_required"], 1)
        self.assertEqual(
            Path(fields["carried_manifest"]).resolve(),
            (root / deps.MANIFEST_NAME).resolve(),
        )
        self.assertTrue(
            any(
                line.startswith("MISSING  planted-missing-program-zzz")
                for line in ctx.out.lines
            ),
            ctx.out.lines,
        )

    def test_the_plant_fails_by_name_from_the_working_directory(self):
        # The plant as the issue ran it: no --root, the command run
        # in the directory carrying the deps.toml.
        root = self.tree(PLANT_TEXT)
        previous = Path.cwd()
        self.addCleanup(os.chdir, previous)
        os.chdir(root)
        ctx = _RootedCtx(None)
        status, _fields = deps.deps(ctx)
        self.assertEqual(status, "FAIL")
        self.assertTrue(
            any(
                "planted-missing-program-zzz" in line
                for line in ctx.out.lines
            ),
            ctx.out.lines,
        )

    def test_a_carried_dep_that_exists_passes_and_is_checked(self):
        ctx = _RootedCtx(str(self.tree(CARRIED_GIT_TEXT)))
        status, fields = deps.deps(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["checked"], 2)
        self.assertTrue(
            any(line.startswith("ok       git") for line in ctx.out.lines),
            ctx.out.lines,
        )
        self.assertTrue(
            any("Also judging" in line for line in ctx.out.lines),
            ctx.out.lines,
        )

    def test_no_carried_manifest_is_byte_identical_to_before(self):
        # A tree carrying no deps.toml: the source set is the
        # aggregate alone, and the report is the report the command
        # has always printed over it.
        empty = self.base / "empty-tree"
        empty.mkdir()
        with_carried_check = _RootedCtx(str(empty))
        status_a, fields_a = deps.deps(with_carried_check)
        with mock.patch.object(deps, "_carried_source", return_value=None):
            without = _RootedCtx(str(empty))
            status_b, fields_b = deps.deps(without)
        self.assertEqual(status_a, status_b)
        self.assertEqual(fields_a, fields_b)
        self.assertEqual(with_carried_check.out.lines, without.out.lines)
        self.assertNotIn("carried_manifest", fields_a)

    def test_a_structural_disagreement_refuses_by_name(self):
        # The carried manifest declares git with a different find
        # than the aggregate's: the merge refuses, naming the dep
        # and both declarers — never a silent merge.
        self.aggregate.write_text(CORE_TEXT, encoding="utf-8")
        clash = CARRIED_GIT_TEXT.replace(
            'find = ["git"]', 'find = ["git", "git.exe"]'
        )
        ctx = _RootedCtx(str(self.tree(clash)))
        status, fields = deps.deps(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields, {"manifest": "unreadable"})
        refusal = "\n".join(ctx.out.lines)
        self.assertIn("'git'", refusal)
        self.assertIn("this tree", refusal)
