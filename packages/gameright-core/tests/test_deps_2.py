from depskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import cli, deps
from depskit import CORE_TEXT, GODOT_TEXT, MANIFEST, MEDIA_TEXT, PLANT_TEXT, SHOT_TEXT, _RootedCtx


class AggregationTests(unittest.TestCase):
    """The per-toolset aggregation (issue #96): the check judges the
    install that is actually running — a dep enters the universe only
    while a toolset declaring it is installed."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

    def source(self, owner: str, text: str) -> tuple[str, Path]:
        path = self.base / f"{owner}.toml"
        path.write_text(text, encoding="utf-8")
        return owner, path

    def test_partial_install_scopes_the_universe(self):
        # Core + media installed, no Godot toolsets: godot is simply
        # not in the universe — the generic-only install the old
        # single manifest failed for lacking it.
        manifest = deps.load_manifests([
            self.source("gameright-core", CORE_TEXT),
            self.source("gameright-media", MEDIA_TEXT),
        ])
        self.assertEqual(
            {d.name for d in manifest}, {"python", "git", "ffmpeg"}
        )

    def test_full_install_scopes_everything(self):
        manifest = deps.load_manifests([
            self.source("gameright-core", CORE_TEXT),
            self.source("gameright-media", MEDIA_TEXT),
            self.source("gameright-godot", GODOT_TEXT),
        ])
        by_name = {d.name: d for d in manifest}
        self.assertIn("godot", by_name)
        self.assertTrue(by_name["godot"].required)
        # git is declared by both core and the Godot toolset and
        # merges: both owners, both prose texts, still required.
        git = by_name["git"]
        self.assertEqual(git.owners, ("gameright-core", "gameright-godot"))
        self.assertIn("core's commands", git.needed_by)
        self.assertIn("the lint writers", git.needed_by)
        self.assertTrue(git.required)

    def test_required_when_any_declaring_toolset_requires(self):
        # Scoping is not softening: xvfb-run is optional for the gates
        # but required by the shot fixture — merged, it is required.
        manifest = deps.load_manifests([
            self.source("gameright-godot", GODOT_TEXT),
            self.source("gameright-godot-shot", SHOT_TEXT),
        ])
        xvfb = {d.name: d for d in manifest}["xvfb-run"]
        self.assertTrue(xvfb.required)

    def test_conflicting_declarations_refused_in_plain_words(self):
        bad = GODOT_TEXT.replace('find = ["git"]', 'find = ["git", "git.exe"]')
        with self.assertRaises(ValueError) as caught:
            deps.load_manifests([
                self.source("gameright-core", CORE_TEXT),
                self.source("gameright-godot", bad),
            ])
        self.assertIn("'git'", str(caught.exception))
        self.assertIn("gameright-godot", str(caught.exception))

    def test_unknown_dep_kind_refused_in_plain_words(self):
        bad = '[x]\nkind = "magic"\nrequired = true\n'
        with self.assertRaises(ValueError) as caught:
            deps.load_manifests([self.source("gameright-fake", bad)])
        self.assertIn("gameright-fake", str(caught.exception))
        self.assertIn("kind must be one of", str(caught.exception))

    def test_missing_manifest_file_refused_in_plain_words(self):
        with self.assertRaises(ValueError) as caught:
            deps.load_manifests(
                [("gameright-fake", self.base / "nope.toml")]
            )
        self.assertIn("gameright-fake", str(caught.exception))

    def test_a_dep_declared_twice_in_one_set_refuses_by_name(self):
        # The fragment form's composition rule (issue #2388):
        # TOML's one-table-per-name rule carried into a set of
        # files — the same dep standing in two of one owner's
        # fragments refuses, naming the dep and the owner.
        first = self.base / "one.toml"
        first.write_text(CORE_TEXT, encoding="utf-8")
        second = self.base / "two.toml"
        second.write_text(CORE_TEXT, encoding="utf-8")
        with self.assertRaises(ValueError) as caught:
            deps.load_manifests([("gameright-core", (first, second))])
        self.assertIn("declared twice", str(caught.exception))
        self.assertIn("gameright-core", str(caught.exception))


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
        self.assertEqual(found[0], deps.CARRIED_OWNER)
        self.assertEqual(
            tuple(p.resolve() for p in found[1]),
            ((root / deps.MANIFEST_NAME).resolve(),),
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
            tuple(p.resolve() for p in sources[1][1]),
            ((root / deps.MANIFEST_NAME).resolve(),),
        )


class FindProgramTests(unittest.TestCase):
    """The one run-time finder (step 5 consolidation): the gates,
    ship's export, and shot's capture all resolve Godot through it,
    driven by the same manifest entry check_all reports on."""

    def setUp(self):
        self.manifest = deps.parse_manifest(MANIFEST)

    def find(self, name="godot", explicit=None, **overrides):
        seams = dict(
            environ={"GODOT_BIN": "/opt/godot"},
            which=lambda n: {"git": "/usr/bin/git"}.get(n),
            exists=lambda path: path == "/opt/godot",
            glob_home=lambda pattern: [],
        )
        seams.update(overrides)
        return deps.find_program(name, explicit, manifest=self.manifest, **seams)

    def test_explicit_file_wins(self):
        import tempfile

        with tempfile.NamedTemporaryFile() as handle:
            self.assertEqual(
                self.find(explicit=handle.name), Path(handle.name)
            )

    def test_explicit_missing_resolves_to_none_not_a_fallback(self):
        # The caller named a binary; a different one must not be
        # silently substituted (the gates' long-standing contract).
        self.assertIsNone(self.find(explicit="/no/such/godot"))

    def test_env_var_is_the_first_manifest_step(self):
        self.assertEqual(self.find(), Path("/opt/godot"))

    def test_path_is_the_second_step(self):
        found = self.find(
            environ={},
            which=lambda n: "/usr/bin/godot" if n == "godot" else None,
        )
        self.assertEqual(found, Path("/usr/bin/godot"))

    def test_pinned_home_install_is_the_last_step(self):
        pinned = "/home/u/.local/share/godot/Godot_v4.7.2-stable_linux.x86_64"
        found = self.find(
            environ={},
            exists=lambda path: path.startswith("/home/u/"),
            glob_home=lambda pattern: [pinned],
        )
        self.assertEqual(found, Path(pinned))

    def test_nothing_found_is_none(self):
        self.assertIsNone(self.find(environ={}, exists=lambda path: False))

    def test_undeclared_name_degrades_to_a_path_lookup_by_name(self):
        found = deps.find_program(
            "git",
            manifest=[],
            environ={},
            which=lambda n: "/usr/bin/git",
            exists=lambda path: False,
            glob_home=lambda pattern: [],
        )
        self.assertEqual(found, Path("/usr/bin/git"))
