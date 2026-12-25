from filecapkit import *  # noqa: F401,F403

class ProveDiffFileCapTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        write(self.root, ".gitignore", "__pycache__/\n")

    def _commit_base(self, routes: str) -> None:
        write(self.root, "design/routes.yaml", routes)
        sized(self.root, "src/base.py", 10)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "base")

    def test_configured_extension_change_selects_file_cap(self):
        self._commit_base(PY_ROUTES)
        sized(self.root, "src/big.py", 5_000)
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("check file-cap: FAIL" in line for line in found.lines))

    def test_python_change_under_the_default_types_selects_file_cap(self):
        # No file_types declared: the defaults make .py a configured
        # extension, so a .py change selects file-cap (and it passes
        # on a small file under the default roots — the tree's code
        # lives in scripts/ here, the default root).
        write(self.root, ".gitignore", "__pycache__/\n")
        sized(self.root, "scripts/base.py", 10)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "base")
        sized(self.root, "scripts/new.py", 20)
        found = prove_diff(self.root, timeout=60)
        self.assertTrue(any("check file-cap: PASS" in line for line in found.lines),
                        found.lines)

    def test_umbrella_judges_file_cap_against_the_baseline(self):
        # Issue #283: the umbrella calls file_cap with no baseline
        # argument, so the conventional baseline file engages on
        # its own — committed standing debt passes the umbrella.
        self._commit_base(PY_ROUTES)
        sized(self.root, "src/big.py", 5_000)
        file_cap(self.root, save_baseline="design/file-cap-baseline.json")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "standing debt, baselined")
        sized(self.root, "src/other.py", 20)
        found = prove_diff(self.root, timeout=60)
        self.assertTrue(
            any("check file-cap: PASS" in line for line in found.lines),
            found.lines,
        )

    def test_gd_change_is_not_double_run_by_file_cap(self):
        # The .gd overlap is script-cap's selection (the Godot
        # toolset's, reached or degraded in the umbrella); file-cap
        # does not also run on it — here the .gd file is over the
        # default cap, so a file-cap run would FAIL the umbrella,
        # while script-cap (stubbed absent via the working tree
        # carrying no Godot side in this fixture's registry view)
        # must be the only cap verdict.
        write(self.root, "design/routes.yaml", "code_roots: [scripts]\n")
        sized(self.root, "scripts/base.gd", 10)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "base")
        sized(self.root, "scripts/big.gd", FILE_CAP_BYTES + 1)
        found = prove_diff(self.root, timeout=60)
        self.assertFalse(
            any("check file-cap" in line for line in found.lines), found.lines
        )


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.log_root = self._tmp.name
        self.tree = Path(self._tmp.name) / "tree"
        write(self.tree, "design/routes.yaml", PY_ROUTES)
        sized(self.tree, "src/small.py", 50)

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self.log_root))
        return code, stream.getvalue().splitlines()

    def test_file_cap_dispatches_and_passes(self):
        code, lines = self.run_cli(
            ["prove", "file-cap", "--root", str(self.tree)]
        )
        self.assertEqual(code, 0, lines)
        self.assertTrue(lines[-1].startswith("RESULT PASS"), lines)

    def test_limit_without_type_dispatches_to_a_refusal(self):
        code, lines = self.run_cli(
            ["prove", "file-cap", "--root", str(self.tree), "--limit", "10"]
        )
        self.assertEqual(code, 1, lines)
        self.assertTrue(lines[-1].startswith("RESULT FAIL"), lines)

    def test_save_baseline_dispatches_and_the_ratchet_holds(self):
        sized(self.tree, "src/big.py", 5_000)
        code, lines = self.run_cli(
            [
                "prove", "file-cap", "--root", str(self.tree),
                "--save-baseline", "design/file-cap-baseline.json",
            ]
        )
        self.assertEqual(code, 0, lines)
        self.assertTrue(
            (self.tree / "design/file-cap-baseline.json").is_file()
        )
        code, lines = self.run_cli(
            ["prove", "file-cap", "--root", str(self.tree)]
        )
        self.assertEqual(code, 0, lines)
        self.assertTrue(lines[-1].startswith("RESULT PASS"), lines)
        self.assertIn("baselined=1", lines[-1])

    def test_save_baseline_with_a_slice_is_refused(self):
        code, lines = self.run_cli(
            [
                "prove", "file-cap", "--root", str(self.tree),
                "--type", "python",
                "--save-baseline", "design/file-cap-baseline.json",
            ]
        )
        self.assertEqual(code, 1, lines)
        self.assertTrue(lines[-1].startswith("RESULT FAIL"), lines)
        self.assertFalse(
            (self.tree / "design/file-cap-baseline.json").exists()
        )






if __name__ == "__main__":
    unittest.main()
