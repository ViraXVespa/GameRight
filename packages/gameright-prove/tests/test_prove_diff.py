from provekit import *  # noqa: F401,F403

class ProveDiffTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_git_repo(Path(self._tmp.name))
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "design/routes.yaml", ROUTES)
        for rel in ROUTED_DOCS:
            write(self.root, rel, "# Doc\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "base")

    def test_negative_timeout_refused(self):
        # Round-14 audit F1 sweep: the umbrella's --timeout gets the
        # same refusal as selftests' — a negative timeout would have
        # every selected check report a timeout that never happened.
        found = prove_diff(self.root, timeout=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-timeout")

    def test_gd_change_degrades_script_cap_without_the_godot_toolset(self):
        # script-cap lives on the Godot side of the split; with
        # gameright-godot absent (simulated by blocking its modules —
        # since step 5 it is installed alongside in the full test
        # environment) the umbrella selects it, cannot reach it, and
        # says so in plain words instead of crashing or silently
        # passing.
        block_godot_toolset(self)
        write(self.root, "scripts/deep/A.gd", "extends Node\n")
        found = prove_diff(self.root, timeout=60)
        # The verdict is PASS, not the INFO of the pre-#546
        # selection: the change also selects diff-drift and
        # diff-claim, which run and pass on it. The degrade
        # itself is unchanged — script-cap reports INFO in
        # plain words, as the lines below pin.
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(any("check script-cap: INFO" in line for line in found.lines))
        self.assertTrue(
            any("needs the Godot toolset (gameright-godot)" in line for line in found.lines)
        )

    def test_gd_change_runs_script_cap_when_the_godot_toolset_is_present(self):
        def fake_script_cap(root, *, limit=10_000):
            return Found(
                lines=["script-cap: stubbed", "DUPE\ta.gd\tscripts/a.gd | scripts/deep/A.gd"],
                status="FAIL",
                fields={"dupes": 1},
            )

        stub_godot_toolset(self, script_cap=fake_script_cap)
        write(self.root, "scripts/deep/A.gd", "extends Node\n")
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("check script-cap: FAIL" in line for line in found.lines))

    def test_gates_flag_degrades_gd_load_without_the_godot_toolset(self):
        block_godot_toolset(self)
        write(self.root, "scripts/deep/A.gd", "extends Node\n")
        found = prove_diff(self.root, timeout=60, gates=True)
        # PASS for the same reason as the script-cap degrade
        # above: diff-drift and diff-claim also run on the
        # change and pass; gd-load's own degrade is the INFO
        # line pinned below.
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(any("check gd-load: INFO" in line for line in found.lines))
        self.assertTrue(
            any("needs the Godot toolset (gameright-godot)" in line for line in found.lines)
        )

    def test_gates_flag_runs_gd_load_when_the_godot_toolset_is_present(self):
        def fake_script_cap(root, *, limit=10_000):
            return Found(lines=["script-cap: stubbed"], status="PASS", fields={})

        def fake_gd_load(root, *, base=None, timeout=120):
            return Found(lines=["gd-load: stubbed"], status="PASS", fields={})

        stub_godot_toolset(self, script_cap=fake_script_cap, gd_load=fake_gd_load)
        write(self.root, "scripts/deep/A.gd", "extends Node\n")
        found = prove_diff(self.root, timeout=60, gates=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(any("check gd-load: PASS" in line for line in found.lines))

    def test_doc_change_selects_load_graph_and_passes(self):
        write(self.root, "design/combat.md", "# Combat\n\nMore design.\n")
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(any("check load-graph: PASS" in line for line in found.lines))

    def test_range_form_proves_committed_changes(self):
        write(self.root, "design/orphan.md", "# Orphan\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "orphan")
        found = prove_diff(self.root, range_spec="HEAD~1...HEAD", timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("check load-graph: FAIL" in line for line in found.lines))

    def test_no_changes_is_info(self):
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checks"], 0)

    def test_bad_range_is_info(self):
        found = prove_diff(self.root, range_spec="nope...nah", timeout=60)
        self.assertEqual(found.status, "INFO")

    def test_non_git_tree_is_info(self):
        plain = self.root / "plain"
        plain.mkdir()
        self.assertEqual(prove_diff(plain).status, "INFO")


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.log_root = self._tmp.name

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self.log_root))
        return code, stream.getvalue().splitlines()

    def test_contracts_dispatches(self):
        code, lines = self.run_cli(["prove", "contracts"])
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))


class CatalogsRootRefusalTests(unittest.TestCase):
    """prove catalogs with no --root outside any project tree
    refuses (issue #137): the old default resolved a pip install's
    site-packages as the root, and the check PASSed vacuously over
    the empty universe it found there — 0 refs, 0 stale. A check
    that cannot find its tree must never report PASS."""

    def test_catalogs_refuses_outside_any_tree(self):
        ctx = types.SimpleNamespace(
            args=types.SimpleNamespace(root=None),
            registry=None,
            out=None,
        )
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                with self.assertRaises(RootRefusal):
                    catalogs(ctx)
            finally:
                os.chdir(cwd)




if __name__ == "__main__":
    unittest.main()
