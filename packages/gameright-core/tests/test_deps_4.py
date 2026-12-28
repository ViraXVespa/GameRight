from depskit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli, deps
from depskit import TOOLSETS, invoked_programs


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
        for owner, roots, manifest_dir in TOOLSETS:
            with self.subTest(toolset=owner):
                programs, finder_names = invoked_programs(roots)
                if manifest_dir is None:
                    self.assertEqual(
                        programs | finder_names, set(),
                        f"{owner} bundles no deps manifest but its "
                        f"sources invoke {sorted(programs | finder_names)} "
                        "— declare them in a manifest of its own, or "
                        "route the call through the owning toolset",
                    )
                    continue
                # The guard reads the composed manifest (issue
                # #2388): the toolset's fragment set, composed by
                # the deps system's own composition.
                manifest = deps.read_manifest_set(
                    owner, tuple(sorted(manifest_dir.glob("*.toml")))
                )
                declared_programs: set[str] = set()
                for dep in manifest:
                    declared_programs.update(dep.find)
                declared_names = {dep.name for dep in manifest}
                self.assertEqual(
                    programs - declared_programs, set(),
                    f"programs invoked in {owner}'s sources but not "
                    f"declared in its manifest ({manifest_dir}): "
                    f"{sorted(programs - declared_programs)}",
                )
                self.assertEqual(
                    finder_names - declared_names, set(),
                    f"deps resolved through find_program in {owner}'s "
                    f"sources but not declared in its manifest "
                    f"({manifest_dir}): "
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
