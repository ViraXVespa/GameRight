"""Deps tests: the manifest, the check logic on a fixtured host, and
the guard that every program the tools invoke is declared."""
import ast
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli, deps

ROOT = Path(__file__).resolve().parents[3]
SCAN_ROOTS = (
    ROOT / "src" / "wdbtools",
    ROOT / "packages" / "gameright-core" / "src" / "gameright" / "core",
    # gameright-media holds the ffmpeg/ffprobe call sites; when the
    # media toolset split out of src/wdbtools (step 4), its src dir
    # joined the scan so the undeclared-call-site guarantee covers it.
    ROOT / "packages" / "gameright-media" / "src" / "gameright" / "media",
    # gameright-prove holds the selftests runner's subprocess call
    # sites; its src dir joined the scan when the prove toolset's
    # generic half split out (step 4), for the same reason.
    ROOT / "packages" / "gameright-prove" / "src" / "gameright" / "prove",
    # gameright-img holds the img surface and the folded imglib
    # library; both src dirs joined the scan when the img toolset
    # split out and the library folded in (steps 4+6), for the
    # same reason.
    ROOT / "packages" / "gameright-img" / "src" / "gameright" / "img",
    ROOT / "packages" / "gameright-img" / "src" / "imglib",
    # gameright-godot holds the gates' and lint's subprocess call
    # sites, and the folded godot_qa kit; both src dirs joined the
    # scan when the Godot toolset split out and the kit folded in
    # (step 5), for the same reason.
    ROOT / "packages" / "gameright-godot" / "src" / "gameright" / "godot",
    ROOT / "packages" / "gameright-godot" / "src" / "godot_qa",
    # gameright-godot-shot holds the shot group's subprocess call
    # sites (the Godot launch, tesseract, the reviewer, the viewer);
    # its src dir joined the scan when the shot toolset split out
    # (step 5), for the same reason.
    ROOT / "packages" / "gameright-godot-shot" / "src" / "gameright" / "godot_shot",
    # gameright-doc holds the roadmap drift read's gh call sites;
    # its src dir joined the scan when `doc roadmap issues` landed
    # (issue #119), for the same reason.
    ROOT / "packages" / "gameright-doc" / "src" / "gameright" / "doc",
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
        manifest = deps.load_manifest(ROOT / "deps.toml")
        names = {d.name for d in manifest}
        # The deps the shipped tools are known to invoke (see the call
        # sites named in deps.toml's needed_by fields).
        for expected in ("python", "git", "ffmpeg", "ffprobe", "godot"):
            self.assertIn(expected, names)
        for dep in manifest:
            self.assertTrue(dep.needed_by, dep.name)
            self.assertTrue(dep.get, dep.name)
            if dep.kind == "program":
                self.assertTrue(dep.find or dep.env, dep.name)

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
        self.assertEqual(deps.manifest_path(), bundle)
        # And the resolution is usable end to end: the manifest loads.
        names = {d.name for d in deps.load_manifest()}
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
        self.assertEqual(deps.manifest_path(), own)

    def test_missing_bundle_keeps_the_historical_answer(self):
        # A broken install (no checkout manifest, no bundle) still
        # resolves to the walk-up path, so the failure names the
        # expected site-packages/deps.toml rather than a new place.
        site = self.base / "venv" / "lib" / "site-packages"
        fake = self.fake_installed_file(site)
        self.point_module_at(fake)
        self.assertEqual(deps.manifest_path(), site / deps.MANIFEST_NAME)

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
            Path(deps.__file__).resolve().parent / "data" / deps.MANIFEST_NAME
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


def invoked_programs() -> set[str]:
    """Program names the shipped code invokes, from its AST.

    Covers the two shapes the codebase uses: a literal argv list whose
    first element is a string (``subprocess.run(["git", ...])``) and a
    literal ``shutil.which("name")`` lookup. Programs reached through a
    variable (the resolved Godot path, say) are not literal call sites
    — see the deps PR for that limit.
    """
    found: set[str] = set()
    paths = [p for root in SCAN_ROOTS for p in sorted(root.glob("*.py"))]
    for path in paths:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            func = node.func
            attr = func.attr if isinstance(func, ast.Attribute) else ""
            owner = ""
            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                owner = func.value.id
            first = node.args[0]
            if owner == "shutil" and attr == "which":
                if isinstance(first, ast.Constant) and isinstance(first.value, str):
                    found.add(first.value)
            elif owner == "subprocess" and attr in (
                "run", "Popen", "call", "check_call", "check_output",
            ):
                if isinstance(first, (ast.List, ast.Tuple)) and first.elts:
                    head = first.elts[0]
                    if isinstance(head, ast.Constant) and isinstance(head.value, str):
                        found.add(head.value)
    return found


class GuardTests(unittest.TestCase):
    def test_every_invoked_program_is_declared(self):
        manifest = deps.load_manifest(ROOT / "deps.toml")
        declared: set[str] = set()
        for dep in manifest:
            declared.update(dep.find)
        undeclared = invoked_programs() - declared
        self.assertEqual(
            undeclared, set(),
            "programs invoked in the tools' sources but not declared in "
            f"deps.toml: {sorted(undeclared)} — declare them there",
        )

    def test_scan_actually_sees_the_known_call_site(self):
        # The guard is only worth anything if it finds git, which
        # look.py and changelog.py invoke by literal argv.
        self.assertIn("git", invoked_programs())


if __name__ == "__main__":
    unittest.main()
