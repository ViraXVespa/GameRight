"""Deps tests: the manifests, the aggregation, the check logic on a
fixtured host, and the guard that every program a toolset invokes is
declared in that toolset's own manifest (issue #96)."""
import ast
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli, deps

ROOT = Path(__file__).resolve().parents[3]

# The per-toolset layout (issue #96): each toolset's source roots and
# the manifest that must declare what those sources invoke — or None
# for a toolset that invokes nothing external itself (look rides
# core's shared git helper; img's module deps are its pyproject's,
# by the standing boundary) and therefore bundles no manifest.
# Prove bundles one since issue #472: its baselines module runs git
# itself for the --baseline-base judgement (its runner executing
# other programs' own argv is core's helper work, not an invocation
# of prove's own).
TOOLSETS = (
    (
        "gameright-core",
        (ROOT / "packages" / "gameright-core" / "src" / "gameright" / "core",),
        ROOT / "deps.toml",
    ),
    (
        "gameright-media",
        (ROOT / "packages" / "gameright-media" / "src" / "gameright" / "media",),
        ROOT / "packages" / "gameright-media" / "src" / "gameright" / "media" / "data" / "deps.toml",
    ),
    (
        "gameright-godot",
        (
            ROOT / "packages" / "gameright-godot" / "src" / "gameright" / "godot",
            ROOT / "packages" / "gameright-godot" / "src" / "godot_qa",
        ),
        ROOT / "packages" / "gameright-godot" / "src" / "gameright" / "godot" / "data" / "deps.toml",
    ),
    (
        "gameright-godot-shot",
        (ROOT / "packages" / "gameright-godot-shot" / "src" / "gameright" / "godot_shot",),
        ROOT / "packages" / "gameright-godot-shot" / "src" / "gameright" / "godot_shot" / "data" / "deps.toml",
    ),
    (
        "gameright-look",
        (ROOT / "packages" / "gameright-look" / "src" / "gameright" / "look",),
        None,
    ),
    (
        "gameright-doc",
        (ROOT / "packages" / "gameright-doc" / "src" / "gameright" / "doc",),
        ROOT / "packages" / "gameright-doc" / "src" / "gameright" / "doc" / "data" / "deps.toml",
    ),
    (
        "gameright-prove",
        (ROOT / "packages" / "gameright-prove" / "src" / "gameright" / "prove",),
        ROOT / "packages" / "gameright-prove" / "src" / "gameright" / "prove" / "data" / "deps.toml",
    ),
    (
        "gameright-img",
        (
            ROOT / "packages" / "gameright-img" / "src" / "gameright" / "img",
            ROOT / "packages" / "gameright-img" / "src" / "imglib",
        ),
        None,
    ),
    (
        "gameright-signal",
        (ROOT / "packages" / "gameright-signal" / "src" / "gameright" / "signal",),
        ROOT / "packages" / "gameright-signal" / "src" / "gameright" / "signal" / "data" / "deps.toml",
    ),
)

MANIFEST = """
[git]
kind = "program"
required = true
find = ["git"]
version_args = ["--version"]
needed_by = "tests"
get = "Install git."

[godot]
kind = "program"
required = true
find = ["godot"]
env = "GODOT_BIN"
home_glob = ".local/share/godot/Godot_v*-stable_linux.x86_64"
version_args = ["--version"]
needed_by = "tests"
get = "Install Godot."

[xvfb-run]
kind = "program"
required = false
find = ["xvfb-run"]
needed_by = "tests"
get = "Install xvfb."

[python]
kind = "python"
required = true
min_version = "3.11"
needed_by = "tests"
get = "Install Python."

[pillow]
kind = "python-module"
required = false
module = "PIL"
needed_by = "tests"
get = "pip install Pillow."
"""


def fake_seams(**overrides):
    """Host seams for a machine that has git (PATH) and Godot ($GODOT_BIN)."""
    seams = dict(
        environ={"GODOT_BIN": "/opt/godot"},
        which=lambda name: {"git": "/usr/bin/git"}.get(name),
        exists=lambda path: path == "/opt/godot",
        glob_home=lambda pattern: [],
        probe=lambda argv: {
            "/usr/bin/git": "git version 2.43.0",
            "/opt/godot": "4.7.2.stable.official.abc",
        }.get(argv[0], ""),
        python_version=(3, 12, 3),
        module_version=lambda module: None,
    )
    seams.update(overrides)
    return seams


class ManifestTests(unittest.TestCase):
    def test_repo_manifest_parses_and_is_complete(self):
        # The repo-root deps.toml is now gameright-core's manifest
        # (issue #96): the interpreter, git for core's shared
        # helper and its own commands, and gh for status packet's
        # watched-repo reads (issue #148).
        manifest = deps.parse_manifest((ROOT / "deps.toml").read_text(encoding="utf-8"))
        names = {d.name for d in manifest}
        self.assertEqual(names, {"python", "git", "gh", "godot"})
        for dep in manifest:
            self.assertTrue(dep.needed_by, dep.name)
            self.assertTrue(dep.get, dep.name)
            if dep.kind == "program":
                self.assertTrue(dep.find or dep.env, dep.name)

    def test_checkout_manifests_together_declare_the_full_set(self):
        # Aggregating the checkout's per-toolset manifests by hand
        # (the runtime aggregation discovers the installed copies)
        # must reproduce the universe the old single manifest
        # declared: the deps the shipped tools are known to invoke.
        sources = [
            (owner, path) for owner, _roots, path in TOOLSETS if path
        ]
        if not all(path.is_file() for _owner, path in sources):
            self.skipTest(
                "checkout per-toolset manifests not all present "
                "(single-package context)"
            )
        manifest = deps.load_manifests(sources)
        names = {d.name for d in manifest}
        for expected in (
            "python", "git", "ffmpeg", "ffprobe", "godot", "tesseract",
            "xvfb-run", "fc-match", "pillow", "godot-qa", "viewer", "gh",
        ):
            self.assertIn(expected, names)
        by_name = {d.name: d for d in manifest}
        # Godot is declared by the two toolsets whose commands run
        # it, and merges into one required entry. (The ship group's
        # declaration was the third until issue #98 folded it into
        # gameright-godot's manifest with the group itself.)
        # gameright-core also declares it — optionally, since
        # issue #539: setup proof resolves it through the shared
        # finder for the gd-load fingerprint, and never runs it.
        self.assertEqual(
            set(by_name["godot"].owners),
            {"gameright-core", "gameright-godot", "gameright-godot-shot"},
        )
        self.assertTrue(by_name["godot"].required)
        self.assertTrue(by_name["git"].required)
        # gameright-media is godot-shot's one cross-toolset reach
        # (shot movie's encode, issue #209): declared in godot-shot's
        # own manifest as an optional python-module — the deps face of
        # the package's optional `movie` extra — and its remedy names
        # the published extra, never a checkout path.
        media_dep = by_name["gameright-media"]
        self.assertEqual(set(media_dep.owners), {"gameright-godot-shot"})
        self.assertFalse(media_dep.required)
        self.assertEqual(media_dep.kind, "python-module")
        self.assertEqual(media_dep.module, "gameright.media")
        self.assertIn("gameright-godot-shot[movie]", media_dep.get)

    def test_no_manifest_remedy_assumes_a_checkout(self):
        # The bundled manifests travel with installed distributions,
        # so a remedy that names a repo path (./packages/...) or says
        # "from this repo" cannot be followed by a user who installed
        # from PyPI (issue #116). Remedies name the published
        # distribution, a package manager, or a download URL.
        sources = [
            (owner, path) for owner, _roots, path in TOOLSETS if path
        ]
        if not all(path.is_file() for _owner, path in sources):
            self.skipTest(
                "checkout per-toolset manifests not all present "
                "(single-package context)"
            )
        for owner, path in sources:
            for dep in deps.parse_manifest(path.read_text(encoding="utf-8")):
                self.assertNotIn("./packages", dep.get, (owner, dep.name))
                self.assertNotIn("from this repo", dep.get, (owner, dep.name))
        # The godot-qa remedy (the reported instance) names the
        # published distribution.
        godot_manifest = deps.parse_manifest(
            (ROOT / "packages/gameright-godot/src/gameright/godot/data/deps.toml").read_text(encoding="utf-8"))
        by_name = {d.name: d for d in godot_manifest}
        self.assertIn(
            "python3 -m pip install gameright-godot",
            by_name["godot-qa"].get,
        )

    def test_parse_rejects_bad_kind(self):
        with self.assertRaises(ValueError):
            deps.parse_manifest('[x]\nkind = "magic"\nrequired = true\n')

    def test_parse_rejects_program_without_a_way_to_find_it(self):
        with self.assertRaises(ValueError):
            deps.parse_manifest(
                '[x]\nkind = "program"\nrequired = true\n'
                'needed_by = "t"\nget = "g"\n'
            )

    def test_parse_rejects_missing_prose(self):
        with self.assertRaises(ValueError):
            deps.parse_manifest(
                '[x]\nkind = "program"\nrequired = true\nfind = ["x"]\n'
            )


CORE_TEXT = """
[python]
kind = "python"
required = true
min_version = "3.11"
needed_by = "everything"
get = "Install Python."

[git]
kind = "program"
required = true
find = ["git"]
version_args = ["--version"]
needed_by = "core's commands"
get = "Install git."
"""

MEDIA_TEXT = """
[ffmpeg]
kind = "program"
required = true
find = ["ffmpeg"]
version_args = ["-version"]
needed_by = "media clip"
get = "Install ffmpeg."
"""

GODOT_TEXT = """
[godot]
kind = "program"
required = true
find = ["godot"]
env = "GODOT_BIN"
version_args = ["--version"]
needed_by = "the prove gates"
get = "Install Godot."

[git]
kind = "program"
required = true
find = ["git"]
version_args = ["--version"]
needed_by = "the lint writers"
get = "Install git."

[xvfb-run]
kind = "program"
required = false
find = ["xvfb-run"]
needed_by = "display-mode gates"
get = "Install xvfb."
"""

SHOT_TEXT = """
[xvfb-run]
kind = "program"
required = true
find = ["xvfb-run"]
needed_by = "shot capture in this fixture"
get = "Install xvfb."
"""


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


class _FakeOut:
    def __init__(self):
        self.lines: list[str] = []

    def line(self, text):
        self.lines.append(text)


class _FakeCtx:
    def __init__(self):
        self.out = _FakeOut()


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


PYTHON_ONLY_TEXT = """
[python]
kind = "python"
required = true
min_version = "3.11"
needed_by = "everything"
get = "Install Python."
"""

PLANT_TEXT = """
[planted-missing-program-zzz]
kind = "program"
required = true
find = ["planted-missing-program-zzz"]
needed_by = "the plant fixture"
get = "It does not exist; that is the point of the plant."
"""

CARRIED_GIT_TEXT = """
[git]
kind = "program"
required = true
find = ["git"]
version_args = ["--version"]
needed_by = "this tree's own workflow"
get = "Install git."
"""


class _RootedCtx:
    """A handler ctx carrying a --root arg (the CLI's shape)."""

    def __init__(self, root):
        self.out = _FakeOut()
        self.args = type("Args", (), {"root": root})()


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


class ManifestPathTests(unittest.TestCase):
    """Where manifest_path() finds the manifest: a checkout's own
    deps.toml wins; a bare installed distribution (no checkout around
    the installed file) falls back to the copy bundled in the package
    — the resolution that makes `prove deps` work for installed users
    at all (it previously always ended manifest=unreadable for them).
    """

    def setUp(self):
        import tempfile

        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self._real_file = deps.__file__
        self.addCleanup(setattr, deps, "__file__", self._real_file)

    def fake_installed_file(self, site: Path) -> Path:
        """A deps.py path in a fake installed layout under ``site``."""
        core = site / "gameright" / "core"
        core.mkdir(parents=True)
        return core / "deps.py"

    def point_module_at(self, fake_file: Path):
        deps.__file__ = str(fake_file)

    def test_installed_layout_resolves_the_bundled_copy(self):
        site = self.base / "venv" / "lib" / "site-packages"
        fake = self.fake_installed_file(site)
        bundle = fake.parent / "data" / deps.MANIFEST_NAME
        bundle.parent.mkdir()
        bundle.write_text(MANIFEST, encoding="utf-8")
        self.point_module_at(fake)
        self.assertEqual(deps.manifest_path(), bundle.resolve())
        # And the resolution is usable end to end: the manifest loads.
        names = {d.name for d in deps.parse_manifest(deps.manifest_path().read_text(encoding="utf-8"))}
        self.assertIn("godot", names)

    def test_checkout_manifest_wins_over_the_bundle(self):
        checkout = self.base / "checkout"
        site = checkout / "venv" / "lib" / "site-packages"
        fake = self.fake_installed_file(site)
        bundle = fake.parent / "data" / deps.MANIFEST_NAME
        bundle.parent.mkdir()
        bundle.write_text(MANIFEST, encoding="utf-8")
        own = checkout / deps.MANIFEST_NAME
        own.write_text(MANIFEST, encoding="utf-8")
        self.point_module_at(fake)
        self.assertEqual(deps.manifest_path(), own.resolve())

    def test_missing_bundle_keeps_the_historical_answer(self):
        # A broken install (no checkout manifest, no bundle) still
        # resolves to the walk-up path, so the failure names the
        # expected site-packages/deps.toml rather than a new place.
        site = self.base / "venv" / "lib" / "site-packages"
        fake = self.fake_installed_file(site)
        self.point_module_at(fake)
        self.assertEqual(deps.manifest_path(), (site / deps.MANIFEST_NAME).resolve())

    def test_bundled_copy_is_identical_to_the_checkout_manifest(self):
        # The bundle is a copy of the one declaration, not a second
        # declaration: the two must never drift. In a single-package
        # context (no checkout around the tests) there is nothing to
        # compare against, so skip with the reason stated.
        checkout_manifest = ROOT / deps.MANIFEST_NAME
        if not checkout_manifest.is_file():
            self.skipTest(
                "no checkout manifest beside the tests "
                "(single-package context)"
            )
        bundled = (
            Path(deps.__file__).resolve().parent.parent / "data" / deps.MANIFEST_NAME
        )
        self.assertTrue(
            bundled.is_file(),
            "the bundled manifest copy is missing from the package",
        )
        self.assertEqual(
            bundled.read_bytes(),
            checkout_manifest.read_bytes(),
            "packages/gameright-core/src/gameright/core/data/deps.toml "
            "has drifted from the repo-root deps.toml — copy the "
            "declaration over; the bundle must stay identical",
        )


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.manifest = deps.parse_manifest(MANIFEST)

    def statuses(self, **overrides):
        return {
            s.dep.name: s
            for s in deps.check_all(self.manifest, **fake_seams(**overrides))
        }

    def test_found_on_path_with_version(self):
        git = self.statuses()["git"]
        self.assertTrue(git.found)
        self.assertEqual(git.version, "2.43.0")
        self.assertIn("PATH", git.where)

    def test_env_var_wins_over_path(self):
        godot = self.statuses()["godot"]
        self.assertTrue(godot.found)
        self.assertEqual(godot.version, "4.7.2")
        self.assertIn("GODOT_BIN", godot.where)

    def test_pinned_home_install_is_the_fallback(self):
        godot = self.statuses(
            environ={},
            glob_home=lambda pattern: ["/home/u/.local/share/godot/Godot_v4.7.2-stable_linux.x86_64"],
            exists=lambda path: path.startswith("/home/u/"),
            probe=lambda argv: "4.7.2.stable.official.abc",
        )["godot"]
        self.assertTrue(godot.found)
        self.assertIn("pinned install", godot.where)

    def test_missing_optional_is_reported_not_fatal(self):
        by_name = self.statuses()
        self.assertFalse(by_name["xvfb-run"].found)
        self.assertFalse(by_name["pillow"].found)

    def test_python_floor(self):
        self.assertTrue(self.statuses()["python"].found)
        old = self.statuses(python_version=(3, 10, 0))["python"]
        self.assertFalse(old.found)
        self.assertIn("3.11", old.problem)

    def test_module_found(self):
        pillow = self.statuses(module_version=lambda m: "10.2.0")["pillow"]
        self.assertTrue(pillow.found)
        self.assertEqual(pillow.version, "10.2.0")

    def test_program_below_min_version_counts_as_missing(self):
        text = MANIFEST.replace(
            'version_args = ["--version"]\nneeded_by = "tests"\nget = "Install git."',
            'version_args = ["--version"]\nmin_version = "99"\nneeded_by = "tests"\nget = "Install git."',
            1,
        )
        self.assertIn('min_version = "99"', text)
        manifest = deps.parse_manifest(text)
        git = {s.dep.name: s for s in deps.check_all(manifest, **fake_seams())}["git"]
        self.assertFalse(git.found)
        self.assertIn("below", git.problem)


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


class HandlerTests(unittest.TestCase):
    def run_deps(self):
        stream = io.StringIO()
        code = cli.main(["prove", "deps"], stream=stream,
                        log_root=Path(self._tmp.name))
        return code, stream.getvalue().splitlines()

    def setUp(self):
        import tempfile
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def test_dispatches_and_ends_with_result(self):
        # Against the real host: git and python are required and present
        # on any machine that can run this suite at all.
        code, lines = self.run_deps()
        self.assertTrue(lines[-1].startswith("RESULT "))
        self.assertTrue(any(line.startswith("ok       git") for line in lines))
        self.assertTrue(any(line.startswith("ok       python") for line in lines))
        self.assertIn(code, (0, 1))


def invoked_programs(roots) -> tuple[set[str], set[str]]:
    """(program names, find_program dep names) the code under ``roots``
    invokes, from its AST.

    Covers the shapes the codebase uses: a literal argv list whose
    first element is a string (``subprocess.run(["git", ...])``), a
    literal ``shutil.which("name")`` lookup, and a literal
    ``find_program("name")`` resolution (the manifest-driven finder —
    the dep name, not a program name). Programs reached through a
    variable that is none of those are not literal call sites — see
    the deps PR for that limit.
    """
    programs: set[str] = set()
    finder_names: set[str] = set()
    paths = [p for root in roots for p in sorted(root.rglob("*.py"))]
    for path in paths:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            func = node.func
            attr = func.attr if isinstance(func, ast.Attribute) else ""
            bare = func.id if isinstance(func, ast.Name) else ""
            owner = ""
            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                owner = func.value.id
            first = node.args[0]
            literal = (
                first.value
                if isinstance(first, ast.Constant)
                and isinstance(first.value, str)
                else None
            )
            if owner == "shutil" and attr == "which":
                if literal is not None:
                    programs.add(literal)
            elif owner == "subprocess" and attr in (
                "run", "Popen", "call", "check_call", "check_output",
            ):
                if isinstance(first, (ast.List, ast.Tuple)) and first.elts:
                    head = first.elts[0]
                    if isinstance(head, ast.Constant) and isinstance(head.value, str):
                        programs.add(head.value)
            elif attr == "find_program" or bare == "find_program":
                if literal is not None:
                    finder_names.add(literal)
    return programs, finder_names


class GuardTests(unittest.TestCase):
    """The call-site guard, per toolset (issue #96): a call site in a
    toolset's sources must be declared in that toolset's manifest —
    and a toolset with no manifest must invoke nothing at all."""

    def test_every_invoked_program_is_declared_by_its_own_toolset(self):
        for owner, roots, manifest_path in TOOLSETS:
            with self.subTest(toolset=owner):
                programs, finder_names = invoked_programs(roots)
                if manifest_path is None:
                    self.assertEqual(
                        programs | finder_names, set(),
                        f"{owner} bundles no deps manifest but its "
                        f"sources invoke {sorted(programs | finder_names)} "
                        "— declare them in a manifest of its own, or "
                        "route the call through the owning toolset",
                    )
                    continue
                manifest = deps.parse_manifest(manifest_path.read_text(encoding="utf-8"))
                declared_programs: set[str] = set()
                for dep in manifest:
                    declared_programs.update(dep.find)
                declared_names = {dep.name for dep in manifest}
                self.assertEqual(
                    programs - declared_programs, set(),
                    f"programs invoked in {owner}'s sources but not "
                    f"declared in its manifest ({manifest_path}): "
                    f"{sorted(programs - declared_programs)}",
                )
                self.assertEqual(
                    finder_names - declared_names, set(),
                    f"deps resolved through find_program in {owner}'s "
                    f"sources but not declared in its manifest "
                    f"({manifest_path}): "
                    f"{sorted(finder_names - declared_names)}",
                )

    def test_scan_actually_sees_the_known_call_sites(self):
        # The guard is only worth anything if it finds git, which
        # core invokes by literal argv, and the Godot resolution,
        # which the gates reach through find_program.
        core_roots = next(roots for name, roots, _ in TOOLSETS if name == "gameright-core")
        programs, _ = invoked_programs(core_roots)
        self.assertIn("git", programs)
        godot_roots = next(roots for name, roots, _ in TOOLSETS if name == "gameright-godot")
        _, finder_names = invoked_programs(godot_roots)
        self.assertIn("godot", finder_names)


if __name__ == "__main__":
    unittest.main()
