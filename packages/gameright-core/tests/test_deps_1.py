from depskit import *  # noqa: F401,F403
import unittest
from unittest import mock
from gameright.core import cli, deps
from depskit import MANIFEST, ROOT, TOOLSETS, _FakeCtx, fake_seams, toolset_sources, toolsets_stand


class ManifestTests(unittest.TestCase):
    def test_repo_manifest_parses_and_is_complete(self):
        # The repo-root fragment set is now gameright-core's
        # manifest (issue #96; the fragment form is issue
        # #2388's): the interpreter, git for core's shared
        # helper and its own commands, and gh for status packet's
        # watched-repo reads (issue #148).
        manifest = deps.read_manifest_set(
            deps.CORE_OWNER, tuple(sorted((ROOT / "deps").glob("*.toml")))
        )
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
        sources = toolset_sources()
        if not toolsets_stand():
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
        # gameright-prove declares it optionally for the platform
        # cases that ask for it (issue #2291).
        self.assertEqual(
            set(by_name["godot"].owners),
            {"gameright-core", "gameright-godot", "gameright-godot-shot",
             "gameright-prove"},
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
        sources = toolset_sources()
        if not toolsets_stand():
            self.skipTest(
                "checkout per-toolset manifests not all present "
                "(single-package context)"
            )
        for owner, paths in sources:
            for dep in deps.read_manifest_set(owner, paths):
                self.assertNotIn("./packages", dep.get, (owner, dep.name))
                self.assertNotIn("from this repo", dep.get, (owner, dep.name))
        # The godot-qa remedy (the reported instance) names the
        # published distribution.
        godot_manifest = deps.read_manifest_set(
            "gameright-godot",
            tuple(sorted(
                (ROOT / "packages/gameright-godot/src/gameright/godot/data/deps").glob("*.toml")
            )),
        )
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


PLATFORM_TEXT = """
[xvfb-run]
kind = "program"
required = true
find = ["xvfb-run"]
platforms = ["linux"]
needed_by = "tests"
get = "Install xvfb."

[godot]
kind = "program"
required = true
find = ["godot"]
env = "GODOT_BIN"
version_args = ["--version"]
needed_by = "tests"
get = "Install Godot."

[godot.home_glob]
linux = ".local/share/godot/Godot_v*-stable_linux.x86_64"
windows = ".local/share/godot/Godot_v*-stable_win64.exe"
macos = ".local/share/godot/Godot.app/Contents/MacOS/Godot"
"""


class PlatformTests(unittest.TestCase):
    """Issue #2296: the check fits the platform it runs on."""

    def setUp(self):
        self.manifest = deps.parse_manifest(PLATFORM_TEXT)

    def test_a_platform_bound_dep_is_not_applicable_elsewhere(self):
        # xvfb-run is required and absent — but judged on a Windows
        # host it does not apply there at all: not applicable, and
        # never counted missing.
        statuses = {
            s.dep.name: s
            for s in deps.check_all(
                self.manifest, platform="windows", **fake_seams()
            )
        }
        xvfb = statuses["xvfb-run"]
        self.assertFalse(xvfb.applicable)
        self.assertFalse(xvfb.found)

    def test_a_platform_bound_dep_is_judged_on_its_platform(self):
        statuses = {
            s.dep.name: s
            for s in deps.check_all(
                self.manifest, platform="linux", **fake_seams()
            )
        }
        xvfb = statuses["xvfb-run"]
        self.assertTrue(xvfb.applicable)
        self.assertFalse(xvfb.found)  # absent on the fixture host

    def test_the_report_names_not_applicable_never_missing(self):
        ctx = _FakeCtx()
        with mock.patch.object(
            deps, "load_manifests", return_value=self.manifest
        ), mock.patch(
            "gameright.core.deps.check.detect_platform",
            return_value="windows",
        ):
            status, fields = deps.deps(ctx)
        # The one required dep that applies (godot, via $GODOT_BIN
        # in the real seams the handler uses) may stand or fall on
        # the real machine; what the specimen pins is the report's
        # shape for the dep that does not apply.
        self.assertEqual(fields["not_applicable"], 1)
        self.assertTrue(
            any(
                line.startswith("n/a      xvfb-run")
                for line in ctx.out.lines
            ),
            ctx.out.lines,
        )
        self.assertFalse(
            any(
                line.startswith("MISSING  xvfb-run")
                for line in ctx.out.lines
            ),
            ctx.out.lines,
        )

    def test_the_pinned_glob_resolves_per_platform(self):
        asked = []

        def glob_home(pattern):
            asked.append(pattern)
            return ["/home/u/godot-bin"]

        for platform, expected in (
            ("linux", ".local/share/godot/Godot_v*-stable_linux.x86_64"),
            ("windows", ".local/share/godot/Godot_v*-stable_win64.exe"),
            ("macos", ".local/share/godot/Godot.app/Contents/MacOS/Godot"),
        ):
            asked.clear()
            statuses = {
                s.dep.name: s
                for s in deps.check_all(
                    self.manifest,
                    platform=platform,
                    **fake_seams(
                        environ={},
                        which=lambda name: None,
                        glob_home=glob_home,
                        exists=lambda path: path == "/home/u/godot-bin",
                        probe=lambda argv: "4.8.stable.official.x",
                    ),
                )
            }
            self.assertEqual(asked, [expected], platform)
            self.assertTrue(statuses["godot"].found, platform)
            self.assertIn("pinned install", statuses["godot"].where)

    def test_an_unknown_platform_name_refuses(self):
        with self.assertRaises(ValueError):
            deps.parse_manifest(
                '[x]\nkind = "program"\nrequired = true\nfind = ["x"]\n'
                'platforms = ["amiga"]\nneeded_by = "t"\nget = "g"\n'
            )
        with self.assertRaises(ValueError):
            deps.parse_manifest(
                '[x]\nkind = "program"\nrequired = true\nfind = ["x"]\n'
                'needed_by = "t"\nget = "g"\n\n'
                '[x.home_glob]\namiga = "x-*"\n'
            )

    def test_platform_declarations_must_agree_across_toolsets(self):
        linux_only = deps.parse_manifest(PLATFORM_TEXT)
        everywhere = deps.parse_manifest(
            PLATFORM_TEXT.replace('platforms = ["linux"]\n', "")
        )
        with self.assertRaises(ValueError):
            deps.merge_manifests(
                [("one", linux_only), ("two", everywhere)]
            )
