from depskit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli, deps
from depskit import MANIFEST, TOOLSETS, invoked_programs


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
