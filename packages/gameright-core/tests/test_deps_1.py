from depskit import *  # noqa: F401,F403
import unittest
from unittest import mock
from gameright.core import cli, deps
from depskit import MANIFEST, ROOT, TOOLSETS, _FakeCtx, fake_seams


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
