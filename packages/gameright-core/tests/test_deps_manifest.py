from depskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli, deps
from depskit import CORE_TEXT, GODOT_TEXT, MEDIA_TEXT, ROOT, SHOT_TEXT, TOOLSETS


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
